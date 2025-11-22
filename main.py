import os
import sys
from dotenv import load_dotenv
from snowflake_client import SnowflakeClient
from agent import DatalakeAgent

def main():
    load_dotenv()
    
    print("❄️ Agentic Text-to-SQL CLI ❄️")
    
    # Credentials
    user = os.getenv("SNOWFLAKE_USER")
    password = os.getenv("SNOWFLAKE_PASSWORD")
    account = os.getenv("SNOWFLAKE_ACCOUNT")
    warehouse = os.getenv("SNOWFLAKE_WAREHOUSE")
    
    if not all([user, password, account, warehouse]):
        print("Error: Missing Snowflake credentials in .env")
        return

    totp = input("Enter MFA TOTP Code: ")
    
    client = SnowflakeClient()
    print("Connecting to Snowflake...")
    success, msg = client.connect(user, password, account, warehouse, totp)
    
    if not success:
        print(f"Connection failed: {msg}")
        return
    
    print("Connected! Initializing Agent...")
    agent = DatalakeAgent(client)
    
    print("\nReady! Type 'exit' to quit.\n")
    
    while True:
        try:
            query = input("User > ")
            if query.lower() in ['exit', 'quit']:
                break
            
            print("\nAgent is thinking...")
            for step in agent.run(query):
                if step["type"] == "thought":
                    print(f"[Thought] {step['content']}")
                elif step["type"] == "sql_execution":
                    print(f"\n[Executing SQL]\n{step['sql']}\n")
                    print(step['result'].to_markdown(index=False))
                elif step["type"] == "final":
                    print(f"\n[Answer]\n{step['content']}\n")
                    
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")

    client.close()
    print("Goodbye!")

if __name__ == "__main__":
    main()
