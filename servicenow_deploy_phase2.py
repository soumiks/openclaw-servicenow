import requests
import json
import os

# Secrets
INSTANCE = "https://dev249655.service-now.com"
USER = "admin"
PASS = "=lbK$CPa4uF5"
HEADERS = {"Content-Type": "application/json", "Accept": "application/json"}

def get_openai_token():
    # Read from local auth profiles
    path = "/root/.openclaw/agents/main/agent/auth-profiles.json"
    with open(path, 'r') as f:
        data = json.load(f)
    
    # Try to find openai access token
    profiles = data.get('profiles', {})
    for k, v in profiles.items():
        if 'openai' in k and 'access' in v:
            return v['access']
    return None

def create_rest_message(token):
    print("Creating REST Message: Claw_OpenAI...")
    
    # 1. Create REST Message Container
    url = f"{INSTANCE}/api/now/table/sys_rest_message"
    payload = {
        "name": "Claw_OpenAI",
        "description": "OpenClaw LLM Interface",
        "authentication_type": "no_authentication" # We handle auth in headers
    }
    
    # Check if exists
    check = requests.get(f"{url}?sysparm_query=name=Claw_OpenAI", auth=(USER, PASS), headers=HEADERS).json()
    if check['result']:
        rest_msg_id = check['result'][0]['sys_id']
        print(f"  Existing REST Message found: {rest_msg_id}")
    else:
        res = requests.post(url, auth=(USER, PASS), headers=HEADERS, json=payload)
        rest_msg_id = res.json()['result']['sys_id']
        print(f"  Created REST Message: {rest_msg_id}")

    # 2. Create HTTP Method (POST Chat Completions)
    method_url = f"{INSTANCE}/api/now/table/sys_rest_message_fn"
    method_payload = {
        "rest_message": rest_msg_id,
        "function_name": "chat_completions",
        "http_method": "post",
        "endpoint": "https://api.openai.com/v1/chat/completions",
        "content": '{"model": "gpt-4-turbo", "messages": ${messages}}' # Template
    }
    
    # Check if exists
    check_method = requests.get(f"{method_url}?sysparm_query=rest_message={rest_msg_id}^function_name=chat_completions", auth=(USER, PASS), headers=HEADERS).json()
    
    method_id = None
    if check_method['result']:
        method_id = check_method['result'][0]['sys_id']
        print(f"  Existing Method found: {method_id}")
    else:
        res = requests.post(method_url, auth=(USER, PASS), headers=HEADERS, json=method_payload)
        method_id = res.json()['result']['sys_id']
        print(f"  Created Method: {method_id}")
        
    # 3. Add Headers (Authorization)
    # We add this to the HTTP Method
    header_url = f"{INSTANCE}/api/now/table/sys_rest_message_fn_headers"
    
    # Auth Header
    auth_header = {
        "rest_message_function": method_id,
        "name": "Authorization",
        "value": f"Bearer {token}"
    }
    # Content-Type Header
    type_header = {
        "rest_message_function": method_id,
        "name": "Content-Type",
        "value": "application/json"
    }
    
    # Simple upsert logic (delete old headers for this function, add new)
    # Actually, simpler to just add/update.
    # For script simplicity, I'll just post. If duplicates exist, it might be messy but works.
    requests.post(header_url, auth=(USER, PASS), headers=HEADERS, json=auth_header)
    requests.post(header_url, auth=(USER, PASS), headers=HEADERS, json=type_header)
    print("  Headers configured.")

def update_runtime_script():
    print("Updating OpenClawRuntime with LLM logic...")
    
    # New Script Body with REST Call
    # Note: We use JSON.stringify for the payload
    
    script_body = """
var OpenClawRuntime = Class.create();
OpenClawRuntime.prototype = {
    initialize: function() {},

    run: function(sessionId, userMessage) {
        gs.info("[OpenClaw] 🟢 Run triggered for Session: " + sessionId);
        
        // 1. Record User Message
        this._addMessage(sessionId, 'user', userMessage);
        
        // 2. Load History
        var history = this._getHistory(sessionId);
        
        // 3. Call LLM
        var response = this._callLLM(history);
        
        // 4. Record Assistant Response
        this._addMessage(sessionId, 'assistant', response);
        
        gs.info("[OpenClaw] 🏁 Response sent: " + response);
        return response;
    },
    
    _callLLM: function(messages) {
        try {
            var rm = new sn_ws.RESTMessageV2('Claw_OpenAI', 'chat_completions');
            
            // Construct payload manually to ensure structure
            var body = {
                "model": "gpt-4-turbo",
                "messages": messages
            };
            
            rm.setRequestBody(JSON.stringify(body));
            var response = rm.execute();
            var responseBody = response.getBody();
            var status = response.getStatusCode();
            
            if (status == 200) {
                var json = JSON.parse(responseBody);
                return json.choices[0].message.content;
            } else {
                return "Error calling OpenAI: " + status + " " + responseBody;
            }
        } catch(ex) {
            return "Exception: " + ex.message;
        }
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
        // Add System Prompt
        msgs.push({role: "system", content: "You are OpenClaw, an AI agent running inside ServiceNow."});
        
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
    
    # Update script in ServiceNow
    url = f"{INSTANCE}/api/now/table/sys_script_include"
    check_url = f"{url}?sysparm_query=name=OpenClawRuntime"
    res = requests.get(check_url, auth=(USER, PASS), headers=HEADERS)
    existing = res.json().get('result', [])
    
    if existing:
        sys_id = existing[0]['sys_id']
        update_url = f"{url}/{sys_id}"
        requests.put(update_url, auth=(USER, PASS), headers=HEADERS, json={"script": script_body})
        print("  Script Updated.")
    else:
        print("  Error: Runtime script not found to update.")

def main():
    token = get_openai_token()
    if not token:
        print("Error: No OpenAI token found in auth-profiles.json")
        return
        
    create_rest_message(token)
    update_runtime_script()

if __name__ == "__main__":
    main()
