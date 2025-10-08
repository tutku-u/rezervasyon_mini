import streamlit as st
import pandas as pd
import datetime
import requests
# import yagmail  # optional if you want Gmail notifications

st.set_page_config(page_title="📅 Eğitim Rezervasyon Sistemi", layout="wide")
st.title("📅 Eğitim Rezervasyon Sistemi")

# --- AYARLAR ---
ADMIN_PASSWORD = "1234"
GOOGLE_SHEET_ENDPOINT = "https://script.google.com/macros/s/AKfycbyO7OI_u609e42GQEqnTkGyw-cOkMuWPPyeiCRf8YCbVeo3nl9VGmoeGuJhOIsORy70/exec"  # <-- kendi URL’inle değiştir

# --- SESSION STATE ---
if "egitimler" not in st.session_state:
    st.session_state.egitimler = pd.DataFrame(
        columns=["Eğitim Adı", "Tarih", "Saat Aralığı", "Renk", "Kontenjan", "Kayıtlı"]
    )
if "katilimcilar" not in st.session_state:
    st.session_state.katilimcilar = pd.DataFrame(
        columns=["İsim", "E-posta", "Eğitim", "Tarih", "Saat Aralığı"]
    )

sayfa = st.sidebar.radio("Menü", ["Katılımcı Girişi", "Admin Paneli"])

# -------------------- KATILIMCI PANELİ --------------------
if sayfa == "Katılımcı Girişi":
    st.header("📚 Eğitim Takvimi ve Kayıt")

    if st.session_state.egitimler.empty:
        st.info("Henüz planlanmış bir eğitim bulunmamaktadır.")
    else:
        st.write("Aşağıdaki takvimden uygun eğitimi seçerek kaydolabilirsiniz:")

        for _, row in st.session_state.egitimler.iterrows():
            kalan = int(row["Kontenjan"]) - int(row["Kayıtlı"])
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
            mevcut = st.session_state.katilimcilar

            if email in mevcut["E-posta"].values:
                st.warning("❌ Bu e-posta adresiyle daha önce kayıt yapılmış.")
            else:
                secili_slot = st.session_state.egitimler[
                    (st.session_state.egitimler["Eğitim Adı"] == egitim_sec)
                    & (st.session_state.egitimler["Tarih"] == tarih)
                    & (st.session_state.egitimler["Saat Aralığı"] == saat_araligi)
                ]
                if secili_slot.empty:
                    st.error("Bu eğitim bulunamadı.")
                else:
                    idx = secili_slot.index[0]
                    kontenjan = int(secili_slot.iloc[0]["Kontenjan"])
                    kayitli = int(secili_slot.iloc[0]["Kayıtlı"])

                    if kayitli >= kontenjan:
                        st.error("⚠️ Bu zaman dilimi dolmuştur. Lütfen başka bir saat seçin.")
                    else:
                        # Katılımcıyı ekle
                        yeni = pd.DataFrame([[isim, email, egitim_sec, tarih, saat_araligi]], columns=mevcut.columns)
                        st.session_state.katilimcilar = pd.concat([mevcut, yeni], ignore_index=True)
                        st.session_state.egitimler.loc[idx, "Kayıtlı"] += 1

                        # Google Sheets'e gönder
                        try:
                            payload = {
                                "isim": isim,
                                "email": email,
                                "egitim": egitim_sec,
                                "tarih": tarih,
                                "saat": saat_araligi
                            }
                            r = requests.post(GOOGLE_SHEET_ENDPOINT, json=payload)
                            if r.text.strip() == "OK":
                                st.success(f"✅ {isim}, {egitim_sec} ({tarih}, {saat_araligi}) kaydınız başarıyla alındı ve Google Drive'a kaydedildi!")
                            else:
                                st.warning("⚠️ Kayıt Google Sheets'e gönderilemedi.")
                        except Exception as e:
                            st.warning(f"Bağlantı hatası: {e}")

                        # (isteğe bağlı) admin e-posta bildirimi
                        # try:
                        #     yag = yagmail.SMTP("your_email@gmail.com", "your_app_password")
                        #     yag.send(
                        #         to="your_email@gmail.com",
                        #         subject=f"Yeni Kayıt: {isim}",
                        #         contents=f"{isim} ({email}) - {egitim_sec} {tarih} {saat_araligi}"
                        #     )
                        # except Exception as e:
                        #     st.warning(f"E-posta bildirimi başarısız: {e}")

# -------------------- ADMIN PANELİ --------------------
elif sayfa == "Admin Paneli":
    st.header("🔐 Admin Paneli")

    sifre = st.text_input("Şifre", type="password")
    if sifre == ADMIN_PASSWORD:
        st.success("Giriş başarılı!")

        sekme = st.tabs(["📅 Eğitim Planlama", "📋 Katılımcı Listesi"])

        # --- EĞİTİM PLANLAMA ---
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
                yeni = pd.DataFrame(
                    [[egitim_adi, str(tarih), saat_araligi, renk, kontenjan, 0]],
                    columns=st.session_state.egitimler.columns
                )
                st.session_state.egitimler = pd.concat([st.session_state.egitimler, yeni], ignore_index=True)
                st.success(f"Eğitim eklendi: {egitim_adi} ({saat_araligi})")

            st.divider()
            st.subheader("Planlanmış Eğitimler")
            st.dataframe(st.session_state.egitimler)

            st.write("🗓️ Renkli Görünüm:")
            for _, row in st.session_state.egitimler.iterrows():
                st.markdown(
                    f"<div style='background-color:{row['Renk']};padding:5px;border-radius:5px;margin:3px'>"
                    f"<b>{row['Eğitim Adı']}</b> — {row['Tarih']} ({row['Saat Aralığı']}) "
                    f"(Kontenjan: {row['Kontenjan']}, Kayıtlı: {row['Kayıtlı']})"
                    "</div>",
                    unsafe_allow_html=True
                )

        # --- KATILIMCI LİSTESİ ---
        with sekme[1]:
            st.subheader("Tüm Katılımcılar (Oturum Boyunca)")
            st.dataframe(st.session_state.katilimcilar)

            st.download_button(
                label="⬇️ Listeyi Excel Olarak İndir",
                data=st.session_state.katilimcilar.to_csv(index=False).encode("utf-8"),
                file_name="katilimcilar.csv",
                mime="text/csv"
            )
    else:
        st.info("Admin paneline erişmek için şifre giriniz.")
