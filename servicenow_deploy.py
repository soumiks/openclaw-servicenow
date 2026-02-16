import requests
import json
import time

INSTANCE = "https://dev249655.service-now.com"
USER = "admin"
PASS = "=lbK$CPa4uF5"

HEADERS = {"Content-Type": "application/json", "Accept": "application/json"}

def create_table(name, label):
    print(f"Creating Table: {name}...")
    url = f"{INSTANCE}/api/now/table/sys_db_object"
    payload = {
        "name": name,
        "label": label,
        "sys_scope": "global",
        "super_class": "sys_metadata" # Extend metadata or base? Usually base is empty
    }
    # For a custom table, we usually don't need super_class if extending Task, but for raw data, we can leave it or extend dl_u_priority.
    # Actually, simpler to not specify super_class for a basic table.
    del payload['super_class']
    
    res = requests.post(url, auth=(USER, PASS), headers=HEADERS, json=payload)
    if res.status_code == 201:
        print(f"  Success! SysID: {res.json()['result']['sys_id']}")
        return res.json()['result']['sys_id']
    else:
        print(f"  Failed: {res.status_code} - {res.text}")
        return None

def create_column(table, col_name, label, type="string", length=40):
    print(f"  Adding Column: {col_name} ({type})...")
    url = f"{INSTANCE}/api/now/table/sys_dictionary"
    payload = {
        "name": table,
        "element": col_name,
        "column_label": label,
        "internal_type": type,
        "max_length": length
    }
    res = requests.post(url, auth=(USER, PASS), headers=HEADERS, json=payload)
    if res.status_code == 201:
        print("    OK")
    else:
        print(f"    Failed: {res.status_code} - {res.text}")

def main():
    # 1. Create Agent Table
    # u_claw_agent
    # Cols: u_name, u_model, u_system_prompt
    agent_id = create_table("u_claw_agent", "Claw Agent")
    if agent_id:
        create_column("u_claw_agent", "u_name", "Name", "string", 100)
        create_column("u_claw_agent", "u_model", "Model", "string", 50)
        create_column("u_claw_agent", "u_system_prompt", "System Prompt", "string", 4000)

    # 2. Create Session Table
    # u_claw_session
    # Cols: u_agent (ref), u_user (ref), u_state
    session_id = create_table("u_claw_session", "Claw Session")
    if session_id:
        create_column("u_claw_session", "u_state", "State", "string", 20)
        # References are harder via API (need reference table), skipping complex types for MVP test
        create_column("u_claw_session", "u_channel", "Channel", "string", 20)

    # 3. Create Message Table
    # u_claw_message
    # Cols: u_session (ref), u_role, u_content
    msg_id = create_table("u_claw_message", "Claw Message")
    if msg_id:
        create_column("u_claw_message", "u_role", "Role", "string", 20)
        create_column("u_claw_message", "u_content", "Content", "string", 4000)
        # Link to session manually via string ID for now if Ref fails

if __name__ == "__main__":
    main()
