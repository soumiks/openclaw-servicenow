import requests
import json

INSTANCE = "https://dev249655.service-now.com"
USER = "claw"
PASS = "c_s:qh:Z:$f:WZ-{E#g1]eo^ypPx,09DA*V;%:qD0c(T^TG_EuBTJO,4KhSuLy,?#wHv7uf.Gd.ry]95et@0eEo(i_M0kT?*2lo<"
HEADERS = {"Content-Type": "application/json", "Accept": "application/json"}

HTML_BODY = """
<?xml version="1.0" encoding="utf-8" ?>
<j:jelly trim="false" xmlns:j="jelly:core" xmlns:g="glide" xmlns:j2="null" xmlns:g2="null">
<style>
    #chat-container { width: 100%; max-width: 800px; margin: 0 auto; height: 80vh; display: flex; flex-direction: column; border: 1px solid #ddd; border-radius: 8px; }
    #messages { flex: 1; overflow-y: auto; padding: 20px; background: #f9f9f9; }
    .message { margin-bottom: 15px; padding: 10px 15px; border-radius: 15px; max-width: 80%; }
    .user { background: #007bff; color: white; align-self: flex-end; margin-left: auto; }
    .assistant { background: #e9ecef; color: #333; align-self: flex-start; }
    #input-area { padding: 20px; background: white; border-top: 1px solid #ddd; display: flex; gap: 10px; }
    #user-input { flex: 1; padding: 10px; border: 1px solid #ddd; border-radius: 4px; }
    button { padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; }
    button:disabled { background: #ccc; }
</style>

<div id="chat-container">
    <div id="messages"></div>
    <div id="input-area">
        <input type="text" id="user-input" placeholder="Type a message..." onkeypress="handleKey(event)"/>
        <button onclick="sendMessage()" id="send-btn">Send</button>
    </div>
</div>

<script>
    var sessionId = null;

    // Init session
    var ga = new GlideAjax('OpenClawClient');
    ga.addParam('sysparm_name', 'initSession');
    ga.getXMLAnswer(function(response) {
        sessionId = response;
        addMessage('assistant', 'Connected to OpenClaw. Session: ' + sessionId);
    });

    function sendMessage() {
        var input = document.getElementById('user-input');
        var text = input.value.trim();
        if (!text) return;

        addMessage('user', text);
        input.value = '';
        document.getElementById('send-btn').disabled = true;

        var ga = new GlideAjax('OpenClawClient');
        ga.addParam('sysparm_name', 'chat');
        ga.addParam('sysparm_session', sessionId);
        ga.addParam('sysparm_message', text);
        ga.getXMLAnswer(function(response) {
            addMessage('assistant', response);
            document.getElementById('send-btn').disabled = false;
        });
    }

    function addMessage(role, text) {
        var div = document.createElement('div');
        div.className = 'message ' + role;
        div.innerText = text;
        document.getElementById('messages').appendChild(div);
        document.getElementById('messages').scrollTop = document.getElementById('messages').scrollHeight;
    }

    function handleKey(e) {
        if (e.key === 'Enter') sendMessage();
    }
</script>
</j:jelly>
"""

CLIENT_SCRIPT_BODY = """
var OpenClawClient = Class.create();
OpenClawClient.prototype = Object.extendsObject(AbstractAjaxProcessor, {
    initSession: function() {
        var s = new GlideRecord('u_claw_session');
        s.insert();
        return s.getUniqueValue();
    },

    chat: function() {
        var sessionId = this.getParameter('sysparm_session');
        var message = this.getParameter('sysparm_message');
        
        var bot = new OpenClawRuntime();
        return bot.run(sessionId, message);
    },

    type: 'OpenClawClient'
});
"""

def deploy_ui():
    print("Deploying Phase 4 (UI)...")
    
    # 1. Create Script Include (Client Callable)
    url = f"{INSTANCE}/api/now/table/sys_script_include"
    payload = {
        "name": "OpenClawClient",
        "script": CLIENT_SCRIPT_BODY,
        "client_callable": True,
        "active": True
    }
    requests.post(url, auth=(USER, PASS), headers=HEADERS, json=payload)
    print("  Client Script Created.")

    # 2. Create UI Page
    url = f"{INSTANCE}/api/now/table/sys_ui_page"
    payload = {
        "name": "claw_chat",
        "html": HTML_BODY,
        "direct": False
    }
    res = requests.post(url, auth=(USER, PASS), headers=HEADERS, json=payload)
    if res.status_code == 201:
        print(f"  UI Page Created! URL: {INSTANCE}/claw_chat.do")
    else:
        print(f"  UI Page Failed: {res.text}")

if __name__ == "__main__":
    deploy_ui()
