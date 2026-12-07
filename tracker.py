import requests
from bs4 import BeautifulSoup
from datetime import datetime
import csv
import os
import re

# Takip edilecek Akakçe veya Cimri PS5 Pro 2TB sayfası
URL = "https://www.akakce.com/ps5/en-ucuz-pro-2-tb-oyun-konsolu-fiyati,760463233.html"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7"
}

def get_prices():
    response = requests.get(URL, headers=HEADERS, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    
    offers = []
    # Akakçe satıcı listesi elemanlarını tara
    for item in soup.select("ul#PL > li"):
        price_el = item.select_one(".pt_v8")
        seller_el = item.select_one(".v_v8")
        link_el = item.select_one("a.iC")
        
        if price_el:
            raw_price = price_el.get_text(strip=True)
            # Sayısal değeri temizle (örn: "88.144,00 TL" -> 88144.00)
            clean_num = re.sub(r"[^\d,]", "", raw_price).replace(",", ".")
            try:
                price_val = float(clean_num)
            except ValueError:
                continue
                
            seller = seller_el.get_text(strip=True) if seller_el else "Bilinmeyen Satıcı"
            link = "https://www.akakce.com" + link_el["href"] if link_el and link_el.has_attr("href") else URL
            
            offers.append({
                "fiyat": price_val,
                "fiyat_metin": raw_price,
                "satici": seller,
                "link": link
            })
            
    # En ucuzdan pahalıya sırala ve ilk 10 teklifi al
    offers.sort(key=lambda x: x["fiyat"])
    return offers[:10]

def update_files(offers):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    csv_file = "fiyat_gecmisi.csv"
    md_file = "README.md"
    
    if not offers:
        print("Fiyat verisi çekilemedi (Bot koruması veya yapı değişikliği olabilir).")
        return

    en_ucuz = offers[0]

    # 1. Geçmiş CSV dosyasına en ucuz fiyatı ekle
    file_exists = os.path.isfile(csv_file)
    with open(csv_file, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Tarih", "En Ucuz Fiyat (TL)", "Satıcı", "Link"])
        writer.writerow([now, en_ucuz["fiyat"], en_ucuz["satici"], en_ucuz["link"]])

    # 2. Güncel Fiyat Listesini Markdown olarak yaz (GitHub ana sayfasında görünür)
    with open(md_file, mode="w", encoding="utf-8") as f:
        f.write(f"# 🎮 PS5 Pro 2 TB Güncel Fiyat Listesi\n\n")
        f.write(f"**Son Güncelleme:** {now} (TSİ)\n\n")
        f.write(f"🔥 **Şu An En Ucuz:** **{en_ucuz['fiyat_metin']}** ({en_ucuz['satici']})\n\n")
        f.write("| Sıra | Fiyat | Satıcı / Platform | Bağlantı |\n")
        f.write("| :--- | :--- | :--- | :--- |\n")
        for idx, offer in enumerate(offers, 1):
            f.write(f"| {idx} | {offer['fiyat_metin']} | {offer['satici']} | [İncele]({offer['link']}) |\n")

if __name__ == "__main__":
    data = get_prices()
    update_files(data)