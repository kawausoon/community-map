import streamlit as st
import folium
from streamlit_folium import st_folium
from supabase import create_client, Client
from datetime import datetime, timezone, timedelta
import random

# 1. ページ設定とUI調整
st.set_page_config(page_title="まちのつながり帖", page_icon="🏘️", layout="centered", initial_sidebar_state="collapsed")
st.markdown("""
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 3rem; max-width: 480px; }
    button[kind="primary"] { height: 3rem; font-size: 1.1rem !important; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] { font-size: 1rem; padding: 10px 16px; }
    </style>
""", unsafe_allow_html=True)

# 2. Supabaseクライアントの初期化
@st.cache_resource
def init_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

supabase = init_supabase()

# 日本時間の簡易フォーマット変換
JST = timezone(timedelta(hours=9))
def format_jst(iso_str: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00")).astimezone(JST)
        return dt.strftime("%m/%d %H:%M")
    except Exception:
        return ""

st.title("🏘️ まちのつながり帖")
tab_map, tab_talk, tab_post = st.tabs(["🗺️ イベント地図", "💬 悩み・相談", "✏️ 投稿する"])

# --- タブ1：イベント地図 ---
with tab_map:
    st.caption("ピンをタップするとイベントの詳細が見られます")
    categories = ["すべて", "お買い物・食", "学び・相談", "子育て・交流", "その他"]
    selected_cat = st.selectbox("ジャンルで絞り込む", categories)

    query = supabase.table("events").select("*").order("id", desc=True)
    if selected_cat != "すべて":
        query = query.eq("category", selected_cat)
    events = query.execute().data

    m = folium.Map(
        location=[35.6475, 139.6555],
        zoom_start=15,
        tiles="https://cyberjapandata.gsi.go.jp/xyz/std/{z}/{x}/{y}.png",
        attr="国土地理院"
    )
    for ev in events:
        popup_html = f"""
        <div style="width:200px; font-size:14px;">
            <b>{ev['title']}</b><br>
            <span style="color:#555;">📅 {ev['date']}</span><br>
            <p style="margin-top:6px;">{ev['desc']}</p>
        </div>
        """
        folium.Marker(
            [ev["lat"], ev["lon"]],
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=ev["title"],
            icon=folium.Icon(color="orange", icon="info-sign")
        ).add_to(m)

    st_folium(m, width=440, height=400, returned_objects=[])

    st.subheader("📋 一覧で見る")
    for ev in events:
        with st.container(border=True):
            st.markdown(f"**{ev['title']}** `{ev['category']}`")
            st.caption(f"📅 {ev['date']}")
            st.write(ev["desc"])

# --- タブ2：匿名悩み相談・会話 ---
with tab_talk:
    col_head, col_ref = st.columns([3, 1])
    col_head.caption("地域の人に匿名で相談したり、ゆるく会話したりできます")
    if col_ref.button("🔄 更新"):
        st.rerun()

    posts = supabase.table("posts").select("*").order("id", desc=True).execute().data
    all_replies = supabase.table("replies").select("*").order("id", desc=False).execute().data

    for p in posts:
        p_id = p["id"]
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            c1.markdown(f"**{p['nickname']}** ・ `{p['area']}`")
            c2.caption(format_jst(p.get("created_at", "")))
            st.info(f"【{p['tag']}】\n\n{p['body']}")

            if st.button(f"❤️ わかる・応援 ({p['empathy']})", key=f"emp_{p_id}"):
                supabase.table("posts").update({"empathy": p["empathy"] + 1}).eq("id", p_id).execute()
                st.rerun()

            post_replies = [r for r in all_replies if r["post_id"] == p_id]
            for r in post_replies:
                st.markdown(f"↳ **{r['nickname']}**: {r['body']}")

            with st.expander("返信を書く"):
                rep_name = st.text_input("ニックネーム", value="地域の仲間", key=f"rname_{p_id}")
                rep_body = st.text_input("メッセージ", placeholder="優しい言葉を心がけましょう", key=f"rbody_{p_id}")
                if st.button("送信する", key=f"rbtn_{p_id}"):
                    if rep_body.strip():
                        supabase.table("replies").insert({
                            "post_id": p_id,
                            "nickname": rep_name.strip() or "匿名さん",
                            "body": rep_body.strip()
                        }).execute()
                        st.rerun()

# --- タブ3：新規投稿 ---
with tab_post:
    post_type = st.radio("投稿の種類を選んでください", ["💬 悩み相談・つぶやき", "🗺️ イベントを登録する"], horizontal=True)

    if post_type == "💬 悩み相談・つぶやき":
        with st.form("talk_form", clear_on_submit=True):
            tag = st.selectbox("相談のスタイル", ["教えてほしい", "ただ聞いてほしい", "おすそわけ・譲ります", "雑談"])
            area = st.selectbox("だいたいのエリア（番地は出ません）", ["中央エリア", "北エリア", "南エリア", "東エリア", "西エリア"])
            nickname = st.text_input("ニックネーム（未入力なら「匿名さん」）", placeholder="例：〇〇好きの住民")
            body = st.text_area("内容（住所や電話番号などの個人情報は書かないでください）", height=120)

            if st.form_submit_button("投稿する", type="primary", use_container_width=True):
                if not body.strip():
                    st.error("内容を入力してください。")
                else:
                    supabase.table("posts").insert({
                        "tag": tag,
                        "nickname": nickname.strip() or "匿名さん",
                        "area": area,
                        "body": body.strip(),
                        "empathy": 0
                    }).execute()
                    st.success("投稿しました！「悩み・相談」タブで確認できます。")

    else:
        with st.form("event_form", clear_on_submit=True):
            ev_title = st.text_input("イベント名", placeholder="例：公園の落ち葉拾いボランティア")
            ev_cat = st.selectbox("ジャンル", ["お買い物・食", "学び・相談", "子育て・交流", "その他"])
            ev_date = st.text_input("開催日時", placeholder="例：12月20日(日) 10:00〜12:00")
            ev_desc = st.text_area("イベントの説明", height=100)
            st.caption("※試作版のため、現在はマップ中心付近に自動でピンが立ちます")

            if st.form_submit_button("地図に登録する", type="primary", use_container_width=True):
                if not ev_title.strip():
                    st.error("イベント名を入力してください。")
                else:
                    supabase.table("events").insert({
                        "title": ev_title.strip(),
                        "category": ev_cat,
                        "date": ev_date.strip(),
                        "lat": 35.6475 + random.uniform(-0.003, 0.003),
                        "lon": 139.6555 + random.uniform(-0.003, 0.003),
                        "desc": ev_desc.strip()
                    }).execute()
                    st.success("イベントを地図に登録しました！")
