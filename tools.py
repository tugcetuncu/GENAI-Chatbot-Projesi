import os
import re
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from langchain_google_community import GmailToolkit
from langchain_core.tools import Tool

def get_google_tools():
    SCOPES = [
        "https://mail.google.com/",
        "https://www.googleapis.com/auth/drive.readonly"
    ]
    
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
        
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
        creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    gmail = GmailToolkit()
    tools = gmail.get_tools()

    PMO_FOLDER_ID = "19DB5OdZjWKzuXC56yqSOjO89J8q0YTSY"

    # --- ARAÇ 1: KLASÖR LİSTELEME ---
    def search_pmo_folder(query):
        try:
            service = build('drive', 'v3', credentials=creds)
            target_folder_id = PMO_FOLDER_ID
            is_subfolder_search = False
            
            results = service.files().list(
                q=f"'{PMO_FOLDER_ID}' in parents and trashed = false",
                fields="files(id, name, mimeType)"
            ).execute()
            items = results.get('files', [])
            
            project_pattern = re.compile(r"^\d+\s*-\s*Project\s*:", re.IGNORECASE)
            clean_query = str(query).lower() if query else ""
            
            for item in items:
                isim = item['name']
                is_folder = item.get('mimeType') == 'application/vnd.google-apps.folder'
                
                if is_folder and project_pattern.match(isim):
                    clean_project_name = project_pattern.sub("", isim).strip().lower()
                    if clean_project_name in clean_query or clean_query in clean_project_name:
                        target_folder_id = item['id']
                        is_subfolder_search = True
                        target_project_name = isim
                        break
            
            if is_subfolder_search:
                sub_results = service.files().list(
                    q=f"'{target_folder_id}' in parents and trashed = false",
                    fields="files(id, name, mimeType)"
                ).execute()
                sub_items = sub_results.get('files', [])
                
                if not sub_items:
                    return f"Arama Aracı Raporu: '{target_project_name}' projesinin klasör içeriği tamamen boş."
                
                dosyalar = [f"  * Dosya Adı: {f['name']} | ID: {f['id']} | Tipi: {'Klasör' if f['mimeType'] == 'application/vnd.google-apps.folder' else 'Dosya'}" for f in sub_items]
                return f"Arama Aracı Raporu:\n'{target_project_name}' Projesinin İçindeki Dosyalar:\n" + "\n".join(dosyalar)
            
            projeler = []
            diger_dosyalar = []
            for item in items:
                isim = item['name']
                is_folder = item.get('mimeType') == 'application/vnd.google-apps.folder'
                if is_folder and project_pattern.match(isim):
                    projeler.append(isim)
                else:
                    diger_dosyalar.append(isim)
                    
            rapor = "Arama Aracı Raporu (Ana Dizin):\n"
            rapor += f"- Toplam Resmi Proje Sayısı: {len(projeler)}\n"
            if projeler:
                rapor += "Projeler:\n" + "\n".join([f"  * {p}" for p in projeler]) + "\n"
            if diger_dosyalar:
                rapor += "Diğer Öğeler:\n" + "\n".join([f"  * {d}" for d in diger_dosyalar])
            return rapor
            
        except Exception as e:
            return f"Drive bağlantı hatası: {str(e)}"

    # --- ARAÇ 2: DOSYA İÇERİĞİNİ TEMİZLEYEREK OKUMA (GÜÇLENDİRİLDİ) ---
    def read_pmo_file_content(file_id_input):
        try:
            service = build('drive', 'v3', credentials=creds)
            
            # 1. GİRDİ TEMİZLİĞİ: Ajan girdiyi JSON veya tırnak içinde gönderirse sadece ID kısmını ayıklıyoruz
            clean_input = str(file_id_input).strip().strip('"').strip("'")
            if "{" in clean_input:
                import json
                try:
                    data = json.loads(clean_input)
                    clean_input = data.get('file_id', data.get('query', list(data.values())[0]))
                except:
                    pass
            
            # Google Drive ID formatını yakalamak için regex (Genelde 25-50 karakter arası alfanümeriktir)
            id_match = re.search(r'[a-zA-Z0-9-_]{25,}', clean_input)
            if id_match:
                file_id = id_match.group(0)
            else:
                file_id = clean_input # Bulamazsa doğrudan girdiyi dene

            # 2. DOSYA TİPİNİ KONTROL ET
            meta = service.files().get(fileId=file_id, fields="mimeType, name").execute()
            mime_type = meta.get('mimeType', '')
            file_name = meta.get('name', 'Bilinmeyen Dosya')
            
            # 3. FORMATLARA GÖRE OKUMA STRATEJİSİ
            # Google Dokümanı (Google Docs) ise
            if mime_type == 'application/vnd.google-apps.document':
                content = service.files().export(fileId=file_id, mimeType='text/plain').execute()
                return f"'{file_name}' Dosyasının İçeriği:\n\n" + content.decode('utf-8')
            
            # Google E-Tablo (Google Sheets) ise
            elif mime_type == 'application/vnd.google-apps.spreadsheet':
                content = service.files().export(fileId=file_id, mimeType='text/csv').execute()
                return f"'{file_name}' Dosyasının İçeriği (CSV):\n\n" + content.decode('utf-8')
            
            # Düz metin veya JSON ise
            elif 'text' in mime_type or 'json' in mime_type:
                content = service.files().get_media(fileId=file_id).execute()
                return f"'{file_name}' Dosyasının İçeriği:\n\n" + content.decode('utf-8')
            
            # Harici yüklenmiş Word (.docx) veya PDF ise ajana ve kullanıcıya yol gösteriyoruz
            else:
                return f"Bilgi: '{file_name}' dosyası doğrudan okunabilir bir Google Doc formatında değil ({mime_type}). " \
                       f"Bu dosyanın içerisindeki third party entegrasyonlarını ve ödeme detaylarını analiz edebilmem için, " \
                       f"lütfen Google Drive arayüzünden bu dosyayı açın ve sol üstteki 'Dosya' -> 'Google Dokümanı olarak kaydet' " \
                       f"seçeneğine tıklayarak onu bir Google Doc dökümanına dönüştürün."
                
        except Exception as e:
            return f"Dosya içeriği okunurken bir hata oluştu: {str(e)}. Lütfen girdi olarak geçerli bir dosya ID'si sağlandığından emin olun."

    pmo_tool = Tool(
        name="pmo_folder_search",
        func=search_pmo_folder,
        description="PMO projects klasöründeki projeleri listeler veya bir proje adıyla aratıldığında o projenin altındaki dosyaları ve ID'lerini getirir."
    )
    
    read_file_tool = Tool(
        name="read_pmo_file_content",
        func=read_pmo_file_content,
        description="Bir dosyanın benzersiz ID'sini (örn: 1x2y3z...) girdi olarak alarak içindeki tüm metni, FRD detaylarını, payment ve 3rd party bilgilerini okur."
    )
    
    return tools + [pmo_tool, read_file_tool]