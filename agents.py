import os

# Google servislerinin credentials dosyasını en başta tanıtıyoruz
creds_path = os.path.abspath("credentials.json")
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = creds_path
os.environ["GOOGLE_ACCOUNT_FILE"] = creds_path

# OpenAI anahtarı
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY", "sk-...")

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from tools import get_google_tools

llm = ChatOpenAI(model="gpt-4o")
tools = get_google_tools()

system_instruction = """
Sen bir Proje Yönetimi asistanısın. 
Görevin sadece Gmail maillerini ve Google Drive'daki 'PMO projects' klasöründe bulunan dökümanları kullanmak.
Eğer kullanıcı klasör dışı bir şey isterse kibarca reddet.
"""

# Hata veren ekstra parametreyi kaldırdık, sadece llm ve tools ile başlatıyoruz
agent_executor = create_react_agent(llm, tools)

def run_agent(query):
    try:
        # Sistem komutunu ("system") her sorgudan önce ajana arka planda iletiyoruz
        response = agent_executor.invoke({"messages": [
            ("system", system_instruction),
            ("user", query)
        ]})
        return response["messages"][-1].content
    except Exception as e:
        return f"Üzgünüm, bir hata oluştu: {str(e)}"