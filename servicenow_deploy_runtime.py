import requests
import json

INSTANCE = "https://dev249655.service-now.com"
USER = "admin"
PASS = "=lbK$CPa4uF5"
HEADERS = {"Content-Type": "application/json", "Accept": "application/json"}

SCRIPT_NAME = "OpenClawRuntime"
SCRIPT_BODY = """
var OpenClawRuntime = Class.create();
OpenClawRuntime.prototype = {
    initialize: function() {
    },

    /*
     * Main Entry Point
     * @param {string} sessionId - SysID of u_claw_session
     * @param {string} userMessage - Text content
     */
    run: function(sessionId, userMessage) {
        gs.info("[OpenClaw] 🟢 Run triggered for Session: " + sessionId);
        
        // 1. Record User Message
        this._addMessage(sessionId, 'user', userMessage);
        
        // 2. Load History
        var history = this._getHistory(sessionId);
        
        // 3. Mock LLM Call (Echo for Phase 1)
        var response = "I heard you say: " + userMessage + ". (LLM Mock)";
        
        // 4. Record Assistant Response
        this._addMessage(sessionId, 'assistant', response);
        
        gs.info("[OpenClaw] 🏁 Response sent: " + response);
        return response;
    },
    
    _addMessage: function(sessionId, role, content) {
        var gr = new GlideRecord('u_claw_message');
        gr.initialize();
        gr.u_session = sessionId;
        gr.u_role = role;
        gr.u_content = content;
        gr.insert();
    },
    
    _getHistory: function(sessionId) {
        var msgs = [];
        var gr = new GlideRecord('u_claw_message');
        gr.addQuery('u_session', sessionId);
        gr.orderBy('sys_created_on');
        gr.query();
        while(gr.next()) {
            msgs.push({
                role: gr.getValue('u_role'),
                content: gr.getValue('u_content')
            });
        }
        return msgs;
    },

    type: 'OpenClawRuntime'
};
"""

def deploy_script():
    print(f"Deploying Script Include: {SCRIPT_NAME}...")
    url = f"{INSTANCE}/api/now/table/sys_script_include"
    
    # Check if exists (to update instead of create)
    check_url = f"{url}?sysparm_query=name={SCRIPT_NAME}"
    res = requests.get(check_url, auth=(USER, PASS), headers=HEADERS)
    existing = res.json().get('result', [])
    
    payload = {
        "name": SCRIPT_NAME,
        "script": SCRIPT_BODY,
        "client_callable": False,
        "active": True
    }
    
    if existing:
        sys_id = existing[0]['sys_id']
        print(f"  Updating existing script ({sys_id})...")
        update_url = f"{url}/{sys_id}"
        r = requests.put(update_url, auth=(USER, PASS), headers=HEADERS, json=payload)
    else:
        print("  Creating new script...")
        r = requests.post(url, auth=(USER, PASS), headers=HEADERS, json=payload)
        
    if r.status_code in [200, 201]:
        print("  ✅ Deployed Successfully!")
    else:
        print(f"  ❌ Failed: {r.status_code} - {r.text}")

if __name__ == "__main__":
    deploy_script()
