import streamlit as st
from datetime import datetime
from twitter import init_driver, twitter_login, scrape_all_timestamps

st.set_page_config(
    page_title="Twitter Scraper",
    page_icon="🔍",
    layout="centered"
)

# CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

:root {
    --primary: #1d9bf0;
    --bg: #f8fafc;
    --card-bg: #ffffff;
    --text: #0f172a;
    --muted: #64748b;
    --border: #e2e8f0;
    --input-bg: #f8fafc;
}

body {
    background: var(--bg);
    color: var(--text);
}

.block-container {
    max-width: 850px;
    padding-top: 2rem;
}

/* Card */
.card {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 28px;
    margin-bottom: 24px;
}

/* Inputs */
input, textarea {
    background: var(--input-bg) !important;
    border-radius: 10px !important;
    border: 1px solid var(--border) !important;
}

/* Button */
.stButton > button {
    background: var(--primary);
    color: white;
    font-weight: 600;
    border-radius: 12px;
    padding: 10px 28px;
    border: none;
    transition: 0.2s;
}

.stButton > button:hover {
    background: #1a8cd8;
}

/* Result box */
.result-box {
    background: var(--input-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    font-family: monospace;
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)

# HEADER
st.markdown("## 🖥️ **Scraper**")
st.markdown(
    "<p style='color:var(--muted); font-size:18px;'>Cari link tweet berdasarkan timestamp</p>",
    unsafe_allow_html=True
)

# FORM

col1, col2 = st.columns(2)
with col1:
    username = st.text_input("Twitter Username", placeholder="username_anda")
with col2:
    password = st.text_input("Twitter Password", placeholder="●●●●●●●", type="password")

st.markdown("---")

account = st.text_input("Username Akun Target", placeholder="username_target")

timestamps_text = st.text_area("Timestamps", placeholder="""contoh: 
2024-10-09 10:54:44+00:00 
2024-09-13 08:55:09+00:00"""
)
st.markdown("<div style='color:var(--muted); font-size:14px; margin-top:-10px; margin-bottom:20px;'>Masukkan satu atau lebih timestamp dalam format ISO 8601, satu per baris.</div>", unsafe_allow_html=True)

st.markdown("</div>", unsafe_allow_html=True)

# RESULT
if st.button("🔗 Cari Link"):
    if not username or not password:
        st.error("Username dan password wajib diisi")
        st.stop()

    try:
        timestamps = [
            datetime.fromisoformat(ts.strip())
            for ts in timestamps_text.splitlines()
            if ts.strip()
        ]
    except:
        st.error("Format timestamp tidak valid")
        st.stop()

    st.info("⏳ Menjalankan Selenium...")
    driver = init_driver()

    st.write("🔑 Login Twitter...")
    twitter_login(driver, username, password)

    st.write("🔍 Scraping...")
    results = scrape_all_timestamps(driver, account, timestamps)
    driver.quit()

    st.success("✅ Selesai")

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("### Hasil Scraping")

    st.markdown("<div class='result-box'>", unsafe_allow_html=True)
    for ts, link in results.items():
        if link:
            st.markdown(f"`{ts}` → [{link}]({link})")
        else:
            st.markdown(f"`{ts}` → ❌ Tidak ditemukan")
    st.markdown("</div></div>", unsafe_allow_html=True)
