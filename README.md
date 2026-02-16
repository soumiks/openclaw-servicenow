# OpenClaw for ServiceNow
## Implementation Plan

**Goal:** Port the OpenClaw Agent Architecture to run natively inside a ServiceNow instance.

---

## 1. Architecture Overview

Instead of a Node.js process managing files and sockets, we use the ServiceNow infrastructure:

| OpenClaw Component | ServiceNow Equivalent |
| :--- | :--- |
| **Gateway Daemon** | **Scripted REST API** (Inbound) + **Business Rules** (Triggers) |
| **Session Store (JSONL)** | **`x_claw_session`** (Table) + **`x_claw_message`** (Table) |
| **Workspace (Files)** | **`x_claw_memory`** (Table) + **Knowledge Base** |
| **Agent Loop (Runtime)** | **`OpenClawRuntime`** (Script Include) |
| **Tools (Skills)** | **Script Includes** (callable by the Runtime) |
| **LLM Interface** | **Outbound REST Message** (Direct to Anthropic/OpenAI) |

---

## 2. Data Model (Schema)

We need a Scoped Application (`x_claw`) with these tables:

### A. Agents (`x_claw_agent`)
Defines the "Persona".
*   `name`: String (e.g., "IT Support Bot")
*   `model`: String (e.g., "claude-3-5-sonnet")
*   `system_prompt`: String (The "Soul")
*   `tools_enabled`: List (Reference to Tools)

### B. Sessions (`x_claw_session`)
Tracks a conversation thread.
*   `agent`: Reference (`x_claw_agent`)
*   `user`: Reference (`sys_user`)
*   `channel`: String ("slack", "whatsapp", "web")
*   `channel_thread_id`: String (External ID for routing)
*   `state`: String ("active", "waiting_for_tool", "closed")

### C. Messages (`x_claw_message`)
The transcript.
*   `session`: Reference (`x_claw_session`)
*   `role`: Choice ("system", "user", "assistant", "tool")
*   `content`: Large String (The text)
*   `tool_call_id`: String (If it was a tool use request)
*   `tool_name`: String

---

## 3. The Runtime Engine (`OpenClawRuntime`)

This is the core Script Include.

**Function: `run(sessionId, userMessage)`**
1.  **Load Context:** Query `x_claw_message` for the last N messages of this session.
2.  **Assemble Payload:** Format messages for the LLM API (OpenAI/Anthropic JSON format).
3.  **Call LLM:** Use `sn_ws.RESTMessageV2` to hit the API.
4.  **Parse Response:**
    *   **Case A (Text):** Save message to DB, send reply to user (via Channel).
    *   **Case B (Tool Call):**
        *   Save "Assistant Request" to DB.
        *   **Execute Tool:** Look up the tool name in the Tool Registry.
        *   Run the tool (e.g., `incident_lookup(id)`).
        *   Save "Tool Output" to DB.
        *   **Loop:** Recursively call `run()` with the new context (Agent Loop).

---

## 4. Tools (The Power)

Tools are just Script Includes with a standard interface.

**Example: `ClawTools_Incident`**
```javascript
var ClawTools_Incident = Class.create();
ClawTools_Incident.prototype = {
    get_incident: function(params) {
        var gr = new GlideRecord('incident');
        if (gr.get(params.sys_id)) {
            return JSON.stringify({
                number: gr.getValue('number'),
                short_description: gr.getValue('short_description'),
                state: gr.getDisplayValue('state')
            });
        }
        return "Error: Incident not found";
    }
};
```

**Security Layer:**
*   The Runtime must verify if the `x_claw_agent` record allows access to `ClawTools_Incident`.
*   We can use **ACLs** to restrict what the Runtime can touch.

---

## 5. Connectivity (The Ears)

### Inbound (Webhooks)
*   **Endpoint:** `/api/x_claw/gateway/message`
*   **Payload:** `{ "channel": "slack", "user_id": "U123", "text": "Help!" }`
*   **Logic:**
    1.  Find/Create `x_claw_session` for this user.
    2.  Insert User Message.
    3.  Trigger `OpenClawRuntime.processAsync(sessionId)`.

### Outbound (Replies)
*   **Abstract Adapter:** A Script Include `ClawAdapter` that handles the specifics.
    *   `sendToSlack(channel, text)`
    *   `sendToTwilio(number, text)`

---

## 6. Development Stages

### Phase 1: The Core (MVP)
*   Table structure.
*   Basic Runtime (Text only, no tools).
*   Test Harness (UI Page to chat with it).

### Phase 2: Tooling
*   Implement `tool_use` logic in the Runtime.
*   Build standard tools: `search_kb`, `get_record`, `update_record`.

### Phase 3: Channels
*   Integrate Twilio (WhatsApp) and Slack.

---

## Next Action
Shall we start **Phase 1**?
I can write the **Update Set XML** (or the background scripts to generate the tables) if you want to apply this to your instance `dev249655`.
