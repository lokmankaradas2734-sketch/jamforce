import streamlit as st
import random
import pandas as pd
import numpy as np

# --- SAYFA AYARLARI ---
st.set_page_config(
    page_title="SUVERA-25 | Akıllı Afet Yönetimi",
    page_icon="💧",
    layout="wide"
)

# --- TASARIM (CSS) ---
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    div[data-testid="stMetric"] {
        background-color: #1e2130;
        padding: 15px;
        border-radius: 10px;
        border-left: 5px solid #00d4ff;
    }
    </style>
    """, unsafe_allow_html=True)

# --- BAŞLIK ---
st.title("💧 SUVERA-25: Akıllı Su Arıtma & Lojistik Paneli")
st.write("📍 *Erzurum Teknik Üniversitesi - Mühendislik Fakültesi*")
st.markdown("---")

# --- ÜST PANEL (METRİKLER) ---
col1, col2, col3 = st.columns(3)
with col1:
    st.metric(label="🔋 Batarya (LiFePO4)", value="%88", delta="⚡ Şarjda")
with col2:
    st.metric(label="🌊 Su Rezervi", value="518 L", delta="-%2 (1sa)")
with col3:
    st.metric(label="🧪 Su Kalitesi (TDS)", value="120 ppm", delta="Güvenli")

st.markdown("---")

# --- ANA SEKMELER ---
tab1, tab2 = st.tabs(["📊 Canlı İzleme", "🧪 Ar-Ge & Test Havuzu"])

with tab1:
    left_col, right_col = st.columns([2, 1])
    with left_col:
        st.subheader("📈 Gerçek Zamanlı Analiz")
        chart_data = pd.DataFrame({
            'Zaman': range(20),
            'TDS (ppm)': [random.randint(118, 122) for _ in range(20)]
        })
        st.area_chart(chart_data.set_index('Zaman'))

    with right_col:
        st.subheader("🕹️ Uzaktan Kontrol")
        st.toggle("🚀 Dalgıç Pompa (12V DC)")
        st.toggle("🛡️ UV Sterilizasyon Modülü", value=True)
        st.toggle("❄️ Don Önleme Sistemi")
        st.info("⚠️ Sistem Notu: Tortu filtresi %40 dolulukta.")

    st.subheader("🗺️ Cihaz Konumu")
    map_data = pd.DataFrame({'lat': [39.9047], 'lon': [41.2679]})
    st.map(map_data)

with tab2:
    st.subheader("🔬 Prototip Test Havuzu Verileri")
    st.write("Cihazın farklı su kaynaklarında yapılan filtrasyon test sonuçları:")

    # Test Verileri Tablosu
    test_data = pd.DataFrame({
        'Kaynak': ['Şebeke Suyu', 'Dere Suyu', 'Yağmur Suyu', 'Kuyu Suyu'],
        'Giriş pH / TDS': ['7.2 / 250', '8.5 / 850', '6.2 / 45', '7.8 / 600'],
        'Çıkış pH / TDS': ['7.1 / 110', '7.4 / 145', '6.8 / 38', '7.2 / 125'],
        'Biyolojik Güvenlik': ['Steril', 'Steril', 'Steril', 'Steril']
    })
    st.table(test_data)

    col_a, col_b = st.columns(2)
    with col_a:
        st.write("🧪 *UV Lambası Etkinlik Testi*")
        st.bar_chart({"Bakteri Öncesi": 100, "Bakteri Sonrası": 0.1})
    with col_b:
        st.write("⚖️ *Anlık pH Seviyesi Takibi*")
        # pH değerini 7.0 - 7.5 arası dengeli gösteren grafik
        ph_data = pd.DataFrame({
            'Zaman': range(10),
            'pH Değeri': [7.2, 7.1, 7.3, 7.2, 7.4, 7.2, 7.1, 7.3, 7.2, 7.2]
        })
        st.line_chart(ph_data.set_index('Zaman'))
        st.info("İdeal pH Aralığı: 6.5 - 8.5 (Sistem Çıktısı: 7.2)")

st.markdown("---")
st.caption("SUVERA-25: Taşınabilir ve Akıllı Afet Çözümü.")