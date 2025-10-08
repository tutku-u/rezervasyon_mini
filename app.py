import streamlit as st
import pandas as pd
import datetime
import requests
import json

# --- PAGE CONFIG ---
st.set_page_config(page_title="📅 Eğitim Rezervasyon Sistemi", layout="wide")
st.title("📅 Eğitim Rezervasyon Sistemi")

# --- AYARLAR ---
ADMIN_PASSWORD = st.secrets["ADMIN_PASSWORD"]
GOOGLE_SHEET_ENDPOINT = st.secrets["GOOGLE_SHEET_ENDPOINT"]

# --- HELPER FUNCTIONS ---------------------------------------------------
def load_lectures():
    """Google Sheets'teki 'Egitimler' sekmesinden tüm eğitimleri çeker"""
    try:
        r = requests.get(GOOGLE_SHEET_ENDPOINT, timeout=10)
        if r.status_code == 200:
            data = r.json()
            if isinstance(data, list) and len(data) > 0:
                return pd.DataFrame(data)
    except Exception as e:
        st.warning(f"Eğitimler yüklenemedi: {e}")
    return pd.DataFrame(columns=["Eğitim Adı","Tarih","Saat Aralığı","Renk","Kontenjan","Kayıtlı"])


def save_lecture_to_google(egitim_adi, tarih, saat_araligi, renk, kontenjan):
    """Yeni eğitim kaydını Google Sheets'e gönderir"""
    payload = {
        "action":"add_lecture",
        "egitim_adi":egitim_adi,
        "tarih":tarih,
        "saat_araligi":saat_araligi,
        "renk":renk,
        "kontenjan":kontenjan,
        "kayitli":0
    }
    headers = {"Content-Type":"application/json"}
    try:
        r = requests.post(GOOGLE_SHEET_ENDPOINT, data=json.dumps(payload), headers=headers, timeout=10)
        return "OK" in r.text
    except Exception as e:
        st.error(f"Google'a kaydedilemedi: {e}")
        return False


def register_participant(isim, email, egitim, tarih, saat_araligi):
    """Katılımcı verisini Google Sheets'e gönderir"""
    payload = {
        "action":"register",
        "isim":isim,
        "email":email,
        "egitim":egitim,
        "tarih":tarih,
        "saat":saat_araligi
    }
    headers = {"Content-Type":"application/json"}
    try:
        r = requests.post(GOOGLE_SHEET_ENDPOINT, data=json.dumps(payload), headers=headers, timeout=10)
        return "OK" in r.text
    except Exception as e:
        st.error(f"Bağlantı hatası: {e}")
        return False

# --- SESSION STATE INIT -------------------------------------------------
if "egitimler" not in st.session_state:
    st.session_state.egitimler = load_lectures()

if "katilimcilar" not in st.session_state:
    st.session_state.katilimcilar = pd.DataFrame(columns=["İsim","E-posta","Eğitim","Tarih","Saat Aralığı"])

# --- SIDEBAR MENU -------------------------------------------------------
sayfa = st.sidebar.radio("Menü", ["Katılımcı Girişi", "Admin Paneli"])

# ------------------------------------------------------------------------
# ---------------------- KATILIMCI GİRİŞİ -------------------------------
# ------------------------------------------------------------------------
if sayfa == "Katılımcı Girişi":
    st.header("📚 Eğitim Takvimi ve Kayıt")

    if st.session_state.egitimler.empty:
        st.info("Henüz planlanmış bir eğitim bulunmamaktadır.")
    else:
        st.write("Aşağıdaki takvimden uygun eğitimi seçerek kaydolabilirsiniz:")

        for _, row in st.session_state.egitimler.iterrows():
            kalan = int(row.get("Kontenjan",0)) - int(row.get("Kayıtlı",0))
            durum = "🟢 Uygun" if kalan > 0 else "🔴 Dolu"
            st.markdown(
                f"<div style='background-color:{row['Renk']};padding:6px;border-radius:6px;margin:4px'>"
                f"<b>{row['Eğitim Adı']}</b> — {row['Tarih']} ({row['Saat Aralığı']}) "
                f"({durum}, kalan: {max(kalan,0)})"
                "</div>",
                unsafe_allow_html=True
            )

        st.divider()
        st.subheader("📝 Kayıt Formu")

        egitim_sec = st.selectbox("Eğitimi Seçiniz", list(st.session_state.egitimler["Eğitim Adı"].unique()))
        alt_df = st.session_state.egitimler[st.session_state.egitimler["Eğitim Adı"] == egitim_sec]
        tarih = st.selectbox("Tarih", list(alt_df["Tarih"].unique()))
        saatler = list(alt_df[alt_df["Tarih"] == tarih]["Saat Aralığı"].unique())
        saat_araligi = st.selectbox("Saat Aralığı", saatler)

        isim = st.text_input("Ad Soyad")
        email = st.text_input("E-posta Adresi")

        if st.button("Kaydı Tamamla"):
            if register_participant(isim, email, egitim_sec, tarih, saat_araligi):
                st.success(f"✅ {isim}, {egitim_sec} ({tarih}, {saat_araligi}) kaydınız başarıyla alındı ve Google Drive'a kaydedildi!")
            else:
                st.warning("⚠️ Kayıt Google Sheets'e gönderilemedi.")

# ------------------------------------------------------------------------
# --------------------------- ADMIN PANEL -------------------------------
# ------------------------------------------------------------------------
elif sayfa == "Admin Paneli":
    st.header("🔐 Admin Paneli")

    sifre = st.text_input("Şifre", type="password")
    if sifre == ADMIN_PASSWORD:
        st.success("Giriş başarılı!")

        sekme = st.tabs(["📅 Eğitim Planlama", "📋 Mevcut Eğitimler"])

        # --- YENİ EĞİTİM EKLE ---
        with sekme[0]:
            st.subheader("Yeni Eğitim Ekle")

            egitim_adi = st.text_input("Eğitim Adı")
            tarih = st.date_input("Tarih Seçiniz", datetime.date.today())
            col1, col2 = st.columns(2)
            with col1:
                bas_saat = st.time_input("Başlangıç Saati", datetime.time(10, 0))
            with col2:
                bit_saat = st.time_input("Bitiş Saati", datetime.time(12, 0))
            renk = st.color_picker("Renk Seçiniz", "#0099ff")
            kontenjan = st.number_input("Kontenjan (maks 50)", 1, 50, 20)

            if st.button("Ekle"):
                saat_araligi = f"{bas_saat.strftime('%H:%M')}–{bit_saat.strftime('%H:%M')}"
                ok = save_lecture_to_google(egitim_adi, str(tarih), saat_araligi, renk, kontenjan)
                if ok:
                    st.success(f"✅ {egitim_adi} ({saat_araligi}) kaydedildi ve Google Sheets'e eklendi!")
                    st.session_state.egitimler = load_lectures()
                else:
                    st.error("❌ Google Sheets'e kaydedilemedi.")

        # --- MEVCUT EĞİTİMLER ---
        with sekme[1]:
            st.subheader("Google Sheets'ten Yüklenen Eğitimler")
            st.dataframe(st.session_state.egitimler)

            st.download_button(
                label="⬇️ Listeyi Excel Olarak İndir",
                data=st.session_state.egitimler.to_csv(index=False).encode("utf-8"),
                file_name="egitimler.csv",
                mime="text/csv"
            )

    else:
        st.info("Admin paneline erişmek için şifre giriniz.")
