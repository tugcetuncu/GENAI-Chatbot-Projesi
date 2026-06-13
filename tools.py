import os
from langchain_google_community import GmailToolkit
from langchain_googledrive.utilities.google_drive import GoogleDriveAPIWrapper
from langchain_core.tools import Tool

def get_google_tools():
    # Gmail araçları (bu kendi yetki sürecini yönetir)
    gmail = GmailToolkit()
    
    # Drive için yetkilendirmeyi tetikleyen token_file parametresini ekledik
    # İlk çalıştırmada terminalde URL verecek ve senden kod isteyecek
    drive = GoogleDriveAPIWrapper(token_file="token.json") 
    
    tools = gmail.get_tools()
    
    def search_pmo_folder(query):
        return drive.list(query=f"name contains 'PMO projects' and trashed = false")

    pmo_tool = Tool(
        name="pmo_folder_search",
        func=search_pmo_folder,
        description="Sadece 'PMO projects' klasöründeki dosyaları aramak ve okumak için kullanılır."
    )
    
    return tools + [pmo_tool]