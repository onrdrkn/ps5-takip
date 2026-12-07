import requests
from bs4 import BeautifulSoup
from datetime import datetime
import csv
import os
import re

AKAKCE_URL = "https://www.akakce.com/ps5/en-ucuz-pro-2-tb-oyun-konsolu-fiyati,760463233.html"
CIMRI_URL = "https://www.cimri.com/oyun-konsollari/en-ucuz-sony-playstation-5-pro-2-tb-oyun-konsolu-fiyatlari,2409285386"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7"
}

def clean_seller_name(raw_name):
    # Başındaki '/' işaretini ve 'Yorum' gibi fazlalıkları temizle
    name = raw_name.lstrip("/").strip()
    name = re.sub(r"\d+[.,]?\d*\s*Yorum.*", "", name).strip()
    return name if name else "Bilinmeyen Satıcı"

def get_akakce_prices():
    offers = []
    try:
        response = requests.get(AKAKCE_URL, headers=HEADERS, timeout=20)
        response.encoding = "utf-8"  # Türkçe karakter bozulmasını önler
        soup = BeautifulSoup(response.text, "html.parser")
        
        for item in soup.select("ul#PL > li"):
            price_el = item.select_one(".pt_v8")
            seller_el = item.select_one(".v_v8")
            link_el = item.select_one("a.iC")
            
            if price_el:
                raw_price = price_el.get_text(strip=True)
                clean_num = re.sub(r"[^\d,]", "", raw_price).replace(",", ".")
                try:
                    price_val = float(clean_num)
                except ValueError:
                    continue
                    
                seller = clean_seller_name(seller_el.get_text(strip=True)) if seller_el else "Satıcı"
                link = "https://www.akakce.com" + link_el["href"] if link_el and link_el.has_attr("href") else AKAKCE_URL
                
                offers.append({
                    "fiyat": price_val,
                    "fiyat_metin": f"{price_val:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", "."),
                    "satici": seller,
                    "kaynak": "Akakçe",
                    "link": link
                })
    except Exception as e:
        print(f"Akakçe hatası: {e}")
    return offers

def get_cimri_prices():
    offers = []
    try:
        response = requests.get(CIMRI_URL, headers=HEADERS, timeout=20)
        response.encoding = "utf-8"
        soup = BeautifulSoup(response.text, "html.parser")
        
        for item in soup.select("div[class*='OfferCard']"):
            text = item.get_text(" ", strip=True)
            price_match = re.search(r"(\d{2,3}\.\d{3}(?:,\d{2})?)\s*TL", text)
            if price_match:
                raw_price = price_match.group(1)
                price_val = float(raw_price.replace(".", "").replace(",", "."))
                
                # Mağaza adını yakala
                merchant_el = item.select_one("img[alt]")
                seller = merchant_el["alt"].strip() if merchant_el and merchant_el.get("alt") else "Cimri Satıcısı"
                link_el = item.select_one("a[href]")
                link = link_el["href"] if link_el else CIMRI_URL
                if link.startswith("/"):
                    link = "https://www.cimri.com" + link
                    
                offers.append({
                    "fiyat": price_val,
                    "fiyat_metin": f"{price_val:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", "."),
                    "satici": clean_seller_name(seller),
                    "kaynak": "Cimri",
                    "link": link
                })
    except Exception as e:
        print(f"Cimri hatası: {e}")
    return offers

def update_files():
    all_offers = get_akakce_prices() + get_cimri_prices()
    if not all_offers:
        print("Fiyat verisi çekilemedi.")
        return

    # En ucuzdan pahalıya sırala ve ilk 15 teklifi al
    all_offers.sort(key=lambda x: x["fiyat"])
    top_offers = all_offers[:15]

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    csv_file = "fiyat_gecmisi.csv"
    md_file = "README.md"
    en_ucuz = top_offers[0]

    file_exists = os.path.isfile(csv_file)
    with open(csv_file, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Tarih", "En Ucuz Fiyat (TL)", "Satıcı", "Kaynak", "Link"])
        writer.writerow([now, en_ucuz["fiyat"], en_ucuz["satici"], en_ucuz["kaynak"], en_ucuz["link"]])

    with open(md_file, mode="w", encoding="utf-8") as f:
        f.write(f"# 🎮 PS5 Pro 2 TB Güncel Fiyat Listesi\n\n")
        f.write(f"**Son Güncelleme:** {now} (TSİ) — *Her 30 dakikada bir otomatik taranır*\n\n")
        f.write(f"🔥 **Şu An En Ucuz:** **{en_ucuz['fiyat_metin']}** ({en_ucuz['satici']} - {en_ucuz['kaynak']})\n\n")
        f.write("| Sıra | Fiyat | Satıcı / Mağaza | Platform | Bağlantı |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- |\n")
        for idx, offer in enumerate(top_offers, 1):
            f.write(f"| {idx} | {offer['fiyat_metin']} | {offer['satici']} | {offer['kaynak']} | [Mağazaya Git]({offer['link']}) |\n")

if __name__ == "__main__":
    update_files()