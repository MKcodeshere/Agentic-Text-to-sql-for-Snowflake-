import streamlit as st
import os
import pandas as pd
from dotenv import load_dotenv
from snowflake_client import SnowflakeClient
from agent import DatalakeAgent

# Load environment variables
load_dotenv()

st.set_page_config(page_title="Agentic Text-to-SQL", page_icon="❄️", layout="wide")

# Custom CSS for modern look
st.markdown("""
<style>
    .stCodeBlock {
        border-radius: 5px;
    }
</style>
""", unsafe_allow_html=True)

def init_session_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "snowflake_client" not in st.session_state:
        st.session_state.snowflake_client = None
    if "agent" not in st.session_state:
        st.session_state.agent = None

init_session_state()

# Sidebar - Connection Configuration
with st.sidebar:
    st.title("🔌 Connection")
    
    # Use env vars as defaults
    default_user = os.getenv("SNOWFLAKE_USER", "")
    default_account = os.getenv("SNOWFLAKE_ACCOUNT", "")
    default_warehouse = os.getenv("SNOWFLAKE_WAREHOUSE", "")
    
    user = st.text_input("User", value=default_user)
    password = st.text_input("Password", type="password", value=os.getenv("SNOWFLAKE_PASSWORD", ""))
    account = st.text_input("Account", value=default_account)
    warehouse = st.text_input("Warehouse", value=default_warehouse)
    totp = st.text_input("MFA TOTP Code", type="password", help="Enter your authenticator code")
    
    if st.button("Connect"):
        if not totp:
            st.error("Please enter the TOTP code.")
        else:
            with st.spinner("Connecting to Snowflake..."):
                client = SnowflakeClient()
                success, msg = client.connect(user, password, account, warehouse, totp)
                if success:
                    st.success("Connected!")
                    st.session_state.snowflake_client = client
                    st.session_state.agent = DatalakeAgent(client)
                else:
                    st.error(f"Connection failed: {msg}")

# Main Interface
st.title("❄️ Agentic Text-to-SQL")
st.caption("Powered by GPT-4.1 & Snowflake")

if not st.session_state.snowflake_client:
    st.info("Please connect to Snowflake using the sidebar to start.")
else:
    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "sql" in message:
                st.code(message["sql"], language="sql")
            if "data" in message:
                st.dataframe(message["data"])

    # Chat Input
    if prompt := st.chat_input("Ask a question about your data..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Generate response
        with st.chat_message("assistant"):
            response_container = st.empty()
            thought_container = st.status("Thinking...", expanded=False)
            
            final_answer = ""
            generated_sql = None
            result_data = None
            
            try:
                for step in st.session_state.agent.run(prompt):
                    if step["type"] == "thought":
                        thought_container.write(step["content"])
                    elif step["type"] == "sql_execution":
                        generated_sql = step["sql"]
                        if step.get("status") == "error":
                            error_msg = step.get("error")
                            thought_container.write(f"❌ SQL Error: {error_msg}")
                            st.error(f"SQL Failed:\n{error_msg}")
                        else:
                            result_data = step["result"]
                            thought_container.write(f"Executed SQL: \n```sql\n{generated_sql}\n```")
                            st.code(generated_sql, language="sql")
                            st.dataframe(result_data)
                    elif step["type"] == "final":
                        final_answer = step["content"]
                        response_container.markdown(final_answer)
                
                thought_container.update(label="Finished!", state="complete", expanded=False)
                
                # Save to history
                msg_data = {"role": "assistant", "content": final_answer}
                if generated_sql:
                    msg_data["sql"] = generated_sql
                if result_data is not None:
                    msg_data["data"] = result_data
                
                st.session_state.messages.append(msg_data)
                
            except Exception as e:
                st.error(f"An error occurred: {str(e)}")
