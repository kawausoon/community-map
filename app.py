import re
import html
import time
import uuid
import base64
import datetime
import requests
import streamlit as st
import folium
from streamlit_folium import st_folium
from supabase import create_client, Client

# ページ設定
st.set_page_config(page_title="みんなの地域ひろば", page_icon="🏘️", layout="centered")

# CSS（メニュー非表示・ボタン色・右下固定ホームボタン・右上固定ハンバーガー・LINE風チャット吹き出し）
st.markdown("""
    <style>
    header[data-testid="stHeader"] {display: none;}
    .stAppDeployButton {display: none;}
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
        /* 画面上部の大きな空白を詰める */
    .block-container, .stMainBlockContainer {
        padding-top: 1.2rem !important;
    }

    h1 {
        font-size: clamp(1.35rem, 8.0vw, 2.2rem) !important;
        white-space: nowrap !important;
    }


    /* つながり処方箋ボタン（ベージュ・大きめ・文字は普通の太さ） */
    .st-key-rx_entry_btn button {
        min-height: 6.5rem !important;
        background-color: #FDF4DC !important;
        border: 2px solid #E2CFA0 !important;
        color: #4A3B22 !important;
    }
    .st-key-rx_entry_btn button p {
        font-size: 1.2rem !important;
        font-weight: normal !important;
    }
    .st-key-rx_entry_btn button:hover {
        background-color: #F7E8C1 !important;
        border-color: #D4BC82 !important;
        color: #3A2D18 !important;
    }



    /* イベントを調べるボタン（水色） */
    .st-key-nav_map_btn button {
        min-height: 3.6rem !important;
        font-size: 1.0rem !important;
        font-weight: bold !important;
        background-color: #E6F2FF !important;
        border: 2px solid #A3CEFA !important;
        color: #1A4971 !important;
    }
    .st-key-nav_map_btn button:hover {
        background-color: #D0E7FF !important;
        border-color: #7BB7F7 !important;
    }

    /* 悩み・相談ボタン（ミントグリーン） */
    .st-key-nav_chat_btn button {
        min-height: 3.6rem !important;
        font-size: 1.0rem !important;
        font-weight: bold !important;
        background-color: #E8F7EE !important;
        border: 2px solid #A3DEC0 !important;
        color: #1E563B !important;
    }
    .st-key-nav_chat_btn button:hover {
        background-color: #D3F0DF !important;
        border-color: #7CCEA4 !important;
    }

    /* 投稿ボタン（ピーチ・コーラル） */
    .st-key-nav_post_btn button {
        min-height: 3.6rem !important;
        font-size: 1.0rem !important;
        font-weight: bold !important;
        background-color: #FDECE6 !important;
        border: 2px solid #F5BFA9 !important;
        color: #6E2C1B !important;
    }
    .st-key-nav_post_btn button:hover {
        background-color: #FADBD0 !important;
        border-color: #EEA386 !important;
    }

    /* 右下固定の正方形ホームボタン（バッジの上・2行表示） */
    .st-key-floating_home_btn {
        position: fixed !important;
        bottom: 88px !important;
        right: 16px !important;
        z-index: 9999 !important;
        width: auto !important;
    }
    .st-key-floating_home_btn button {
        width: 64px !important;
        height: 64px !important;
        min-height: 64px !important;
        padding: 4px 2px !important;
        border-radius: 14px !important;
        background-color: #FFFFFF !important;
        border: 2px solid #D0D7DE !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.16) !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }
    .st-key-floating_home_btn button p {
        white-space: pre-line !important;
        line-height: 1.2 !important;
        font-size: 0.72rem !important;
        font-weight: bold !important;
        color: #333333 !important;
        margin: 0 !important;
    }
    .st-key-floating_home_btn button:hover {
        background-color: #F3F4F6 !important;
        border-color: #9CA3AF !important;
    }

    /* 右上固定のハンバーガーメニュー */
    .st-key-top_hamburger_wrap {
        position: fixed !important;
        top: 14px !important;
        right: 16px !important;
        z-index: 9998 !important;
        width: auto !important;
    }
    .st-key-top_hamburger_wrap button {
        background-color: #FFFFFF !important;
        border: 1px solid #D0D7DE !important;
        border-radius: 10px !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.10) !important;
        padding: 0.35rem 0.65rem !important;
    }

    /* LINE風チャット吹き出し */
    .chat-wrap {
        background-color: #E8EEF5;
        border-radius: 14px;
        padding: 14px 12px;
        margin-bottom: 12px;
    }
    .chat-row-other {
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        margin-bottom: 10px;
    }
    .chat-row-me {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        margin-bottom: 10px;
    }
    .chat-name {
        font-size: 0.78rem;
        color: #555;
        margin: 0 6px 3px 6px;
    }
    .chat-bubble-other {
        background-color: #FFFFFF;
        color: #222;
        padding: 9px 13px;
        border-radius: 16px 16px 16px 4px;
        max-width: 82%;
        box-shadow: 0 1px 2px rgba(0,0,0,0.08);
        word-break: break-word;
        line-height: 1.45;
    }
    .chat-bubble-me {
        background-color: #B7F0B1;
        color: #1A2E1A;
        padding: 9px 13px;
        border-radius: 16px 16px 4px 16px;
        max-width: 82%;
        box-shadow: 0 1px 2px rgba(0,0,0,0.08);
        word-break: break-word;
        line-height: 1.45;
    }
    </style>
""", unsafe_allow_html=True)

# デフォルトの座標と半径（1km）
DEFAULT_LAT = 35.6475
DEFAULT_LON = 139.6555
STATION_RADIUS_M = 1000

# ==========================================
# カード定義（つながり処方箋用・全項目）
# ==========================================
FEELING_CARDS = [
    "誰かと話したい", "仲間がほしい", "友達を作りたい", "一人でいるのが寂しい",
    "地域の人と交流したい", "新しいことを始めたい", "誰かの役に立ちたい",
    "安心できる場所がほしい", "自分の居場所がほしい", "生活に不安がある",
    "子育てについて相談したい", "趣味を見つけたい",
]

TROUBLE_CARDS = [
    "地域に知り合いがいない", "一人暮らしで話し相手がいない", "地域の人と交流する機会がない",
    "近所にどんな施設があるかわからない", "参加できるイベントを知らない", "経済的な余裕がない",
    "子どもの居場所がない", "子育てを相談できる人がいない", "高齢で外出する機会が少ない",
    "障がいや言葉の壁があり、参加しにくい", "地域の活動に参加するきっかけがない",
    "初めての場所に一人で行くのが不安",
]

ACTION_CARDS = [
    "誰かとおしゃべりする", "一緒にご飯を食べる", "同じ趣味を持つ人と交流する",
    "新しい友達を作る", "地域のイベントに参加する", "ボランティア活動をする",
    "料理やものづくりを体験する", "スポーツや運動をする", "子どもと一緒に楽しめる活動に参加する",
    "生活や子育てについて相談する", "勉強や新しい知識を身につける", "まずは見学だけしてみる",
]

PLACE_CARDS = [
    "地域交流カフェ", "子ども食堂", "地域の公民館", "趣味サークル", "料理教室",
    "スポーツ施設", "ボランティアセンター", "地域の交流イベント", "無料学習支援施設",
    "子育て支援センター", "高齢者向け交流施設", "多文化交流施設", "福祉施設・相談窓口",
]

CONNECTION_CARDS = [
    "顔見知りができる", "友達ができる", "一緒に活動する仲間ができる",
    "地域に知り合いが増える", "困ったときに相談できる人ができる",
    "安心して通える居場所ができる", "継続して参加できる活動が見つかる",
    "地域の人との交流が増える",
]

# ==========================================
# イベント投稿用の厳選おすすめ項目（診断カードと完全一致）
# ==========================================
POST_FEELING_CARDS = [
    "誰かと話したい", "仲間がほしい", "地域の人と交流したい",
    "安心できる場所がほしい", "子育てについて相談したい",
]

POST_TROUBLE_CARDS = [
    "地域に知り合いがいない", "一人暮らしで話し相手がいない",
    "子育てを相談できる人がいない", "高齢で外出する機会が少ない",
    "初めての場所に一人で行くのが不安",
]

POST_ACTION_CARDS = [
    "誰かとおしゃべりする", "一緒にご飯を食べる", "ボランティア活動をする",
    "子どもと一緒に楽しめる活動に参加する", "まずは見学だけしてみる",
]

POST_CONNECTION_CARDS = [
    "顔見知りができる", "友達ができる",
    "困ったときに相談できる人ができる", "安心して通える居場所ができる",
]

# ==========================================
# 補助関数：場所検索・申し込み方法・おすすめタグ改行表示
# ==========================================
def geocode_place(query: str):
    if not query or not query.strip():
        return None
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": query.strip(),
            "format": "json",
            "limit": 1,
            "countrycodes": "jp",
        }
        headers = {"User-Agent": "CommunityHirobaApp/1.0"}
        res = requests.get(url, params=params, headers=headers, timeout=5)
        data = res.json()
        if data:
            return (
                round(float(data[0]["lat"]), 6),
                round(float(data[0]["lon"]), 6),
                data[0].get("display_name", query.strip()),
            )
    except Exception:
        pass
    return None

def render_apply_method(apply_text: str):
    text = (apply_text or "").strip()
    if not text:
        st.write("📩 **参加申し込み方法：** 当日そのままご参加ください")
        return
    url_match = re.search(r"https?://[^\s ]+", text)
    if url_match:
        url = url_match.group(0)
        label_text = text.replace(url, "").strip()
        if label_text:
            st.write(f"📩 **参加申し込み方法：** {label_text}")
        else:
            st.write("📩 **参加申し込み方法：** 以下のリンクからお申し込みください")
        st.link_button("📝 参加申し込みページを開く", url)
    else:
        st.write(f"📩 **参加申し込み方法：** {text}")

def render_target_tags(tags: list):
    if not tags:
        return
    tag_set = set(tags)
    groups = [
        ("気持ち", [t for t in FEELING_CARDS if t in tag_set]),
        ("困りごと", [t for t in TROUBLE_CARDS if t in tag_set]),
        ("行動", [t for t in ACTION_CARDS if t in tag_set]),
        ("つながり", [t for t in CONNECTION_CARDS if t in tag_set]),
    ]
    lines = [f"- **{label}：** {' / '.join(items)}" for label, items in groups if items]
    if lines:
        st.markdown("💡 **こんな人におすすめ**\n" + "\n".join(lines))

# ==========================================
# セッション管理（リロードしてもログインを維持）
# ==========================================
@st.cache_resource
def get_session_store() -> dict:
    return {}

session_store = get_session_store()

sid = st.query_params.get("sid")
if sid and sid in session_store and "user" not in st.session_state:
    saved = session_store[sid]
    st.session_state["access_token"] = saved["access_token"]
    st.session_state["refresh_token"] = saved["refresh_token"]
    st.session_state["user"] = saved["user"]

def get_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    client = create_client(url, key)

    access_token = st.session_state.get("access_token")
    refresh_token = st.session_state.get("refresh_token")

    if access_token and refresh_token:
        try:
            res = client.auth.set_session(access_token, refresh_token)
            if res and res.session and res.user:
                st.session_state["access_token"] = res.session.access_token
                st.session_state["refresh_token"] = res.session.refresh_token
                st.session_state["user"] = res.user
                if sid and sid in session_store:
                    session_store[sid] = {
                        "access_token": res.session.access_token,
                        "refresh_token": res.session.refresh_token,
                        "user": res.user,
                    }
        except Exception:
            for k in ["access_token", "refresh_token", "user"]:
                st.session_state.pop(k, None)
            if sid and sid in session_store:
                session_store.pop(sid, None)
            st.query_params.clear()
    return client

supabase = get_supabase()
current_user = st.session_state.get("user")

def save_login_session(session, user):
    new_sid = str(uuid.uuid4())
    st.session_state["access_token"] = session.access_token
    st.session_state["refresh_token"] = session.refresh_token
    st.session_state["user"] = user
    session_store[new_sid] = {
        "access_token": session.access_token,
        "refresh_token": session.refresh_token,
        "user": user,
    }
    st.query_params["sid"] = new_sid

def clear_login_session():
    current_sid = st.query_params.get("sid")
    if current_sid and current_sid in session_store:
        session_store.pop(current_sid, None)
    st.query_params.clear()
    for k in ["access_token", "refresh_token", "user"]:
        st.session_state.pop(k, None)

# 画面遷移状態の管理
if "active_view" not in st.session_state:
    st.session_state.active_view = "main"
if "last_feelings" not in st.session_state:
    st.session_state.last_feelings = []
if "rx_result" not in st.session_state:
    st.session_state.rx_result = None
if "focused_event_id" not in st.session_state:
    st.session_state.focused_event_id = None
if "selected_post_id" not in st.session_state:
    st.session_state.selected_post_id = None

# ==========================================
# 常時表示：右下の正方形トップページへ戻るボタン
# ==========================================
if st.button("🏠\nトップへ", key="floating_home_btn", help="トップページに戻る"):
    st.session_state.active_view = "main"
    st.rerun()

# ==========================================
# トップページ以外：左上に「← 戻る」 ＆ 右上に固定ハンバーガーメニュー（☰）
# ==========================================
if st.session_state.active_view != "main":
    if st.session_state.active_view == "chat_detail":
        if st.button("← 相談一覧へ", key="back_to_chat_list"):
            st.session_state.active_view = "chat"
            st.rerun()
    else:
        if st.button("← 戻る", key="back_to_main_small"):
            st.session_state.active_view = "main"
            st.rerun()

    with st.container(key="top_hamburger_wrap"):
        with st.popover("☰"):
            st.markdown("**メニュー**")
            if st.button("🏠 トップページ", use_container_width=True, key="menu_home"):
                st.session_state.active_view = "main"
                st.rerun()
            if st.button("👤 マイページ" if current_user else "👤 ログイン", use_container_width=True, key="menu_mypage"):
                st.session_state.active_view = "mypage"
                st.rerun()
            if st.button("💊 つながり処方箋", use_container_width=True, key="menu_rx"):
                st.session_state.active_view = "prescription"
                st.rerun()
            if st.button("🗺️ イベントを調べる", use_container_width=True, key="menu_map"):
                st.session_state.active_view = "map"
                st.rerun()
            if st.button("💬 悩み・相談", use_container_width=True, key="menu_chat"):
                st.session_state.active_view = "chat"
                st.rerun()
            if st.button("✍️ 投稿", use_container_width=True, key="menu_post"):
                st.session_state.active_view = "post"
                st.rerun()

# ==========================================
# 画面0：トップページ（タイトル ＋ 5つのボタン）
# ==========================================
if st.session_state.active_view == "main":
    st.title("🏘️ みんなの地域ひろば")
    st.caption("地域のイベント情報・ちょっとした相談・助け合いの場")

    # 1. ログイン / マイページ
    if current_user:
        if st.button("👤 マイページ", use_container_width=True):
            st.session_state.active_view = "mypage"
            st.rerun()
    else:
        if st.button("👤 ログイン", type="primary", use_container_width=True):
            st.session_state.active_view = "mypage"
            st.rerun()

    # 2. つながり処方箋（ベージュ・約2倍の太さ）
    if st.button("💊 つながり処方箋 -今のあなたは？-", use_container_width=True, key="rx_entry_btn"):
        st.session_state.active_view = "prescription"
        st.rerun()
    st.markdown(
        "<p style='text-align: center; font-size: 0.85rem; color: #555; margin-top: -6px; margin-bottom: 12px;'>今のあなたにあったイベントを診断します！</p>",
        unsafe_allow_html=True,
    )

    # 3. イベントを調べる（水色）
    if st.button("🗺️ イベントを調べる", use_container_width=True, key="nav_map_btn"):
        st.session_state.active_view = "map"
        st.rerun()
    st.markdown(
        "<p style='text-align: center; font-size: 0.85rem; color: #555; margin-top: -6px; margin-bottom: 12px;'>地図や一覧から地域のイベント・居場所を探せます。</p>",
        unsafe_allow_html=True,
    )

    # 4. 悩み・相談（ミントグリーン）
    if st.button("💬 悩み・相談", use_container_width=True, key="nav_chat_btn"):
        st.session_state.active_view = "chat"
        st.rerun()
    st.markdown(
        "<p style='text-align: center; font-size: 0.85rem; color: #555; margin-top: -6px; margin-bottom: 12px;'>地域の小さな相談やつぶやきを見て、チャットで話せます。</p>",
        unsafe_allow_html=True,
    )

    # 5. 投稿（ピーチ）
    if st.button("✍️ 投稿", use_container_width=True, key="nav_post_btn"):
        st.session_state.active_view = "post"
        st.rerun()
    st.markdown(
        "<p style='text-align: center; font-size: 0.85rem; color: #555; margin-top: -6px; margin-bottom: 12px;'>新しい悩み・相談の投稿や、地域イベントの登録ができます。</p>",
        unsafe_allow_html=True,
    )

# ==========================================
# 画面A-1：つながり処方箋（診断フォーム）
# ==========================================
elif st.session_state.active_view == "prescription":
    st.subheader("💊 つながり処方箋 -今のあなたは？-")
    st.write("今の気持ちや状況に当てはまるカードをタップして選ぶと、あなたに合った地域の居場所やイベントを提案します。")

    with st.form("prescription_form"):
        st.markdown("#### 1. 気持ちカード（今の気持ちを選ぶ・複数選択可）")
        sel_feelings = st.pills("今はどんな気持ち？", FEELING_CARDS, selection_mode="multi")

        st.markdown("#### 2. 困りごとカード（自分の状況を選ぶ・複数選択可）")
        sel_troubles = st.pills("今はどんな状況？", TROUBLE_CARDS, selection_mode="multi")

        st.markdown("#### 3. 行動カード（どんなことをしてみたいか選ぶ・複数選択可）")
        sel_actions = st.pills("何をしてみたい？", ACTION_CARDS, selection_mode="multi")

        st.markdown("#### 4. 居場所カード（該当する場所を一つ選ぶ）")
        sel_place = st.pills("どこに行ってみたい？", PLACE_CARDS, selection_mode="single")

        st.markdown("#### 5. つながりカード（参加後に目指す状態を選ぶ・複数選択可）")
        sel_connections = st.pills("参加したあと、どうなれたら嬉しい？", CONNECTION_CARDS, selection_mode="multi")

        submitted_rx = st.form_submit_button("📋 処方箋をつくる", type="primary", use_container_width=True)

    if submitted_rx:
        if not sel_place:
            st.warning("「4. 居場所カード」を1つ選択してください。")
        else:
            st.session_state.last_feelings = sel_feelings or []
            st.session_state.rx_result = {
                "feelings": sel_feelings or [],
                "troubles": sel_troubles or [],
                "actions": sel_actions or [],
                "place": sel_place,
                "connections": sel_connections or [],
            }
            st.session_state.active_view = "prescription_loading"
            st.rerun()

# ==========================================
# 画面A-2：処方箋を作成中（ローディング画面・各0.8秒）
# ==========================================
elif st.session_state.active_view == "prescription_loading":
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        "<h2 style='text-align: center;'>✨ つながり処方箋を作成中！！ ✨</h2>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='text-align: center; font-size: 1.05rem;'>あなたにぴったりの居場所を探しています！ちょっと待っててね！</p>",
        unsafe_allow_html=True,
    )

    progress_bar = st.progress(0)
    status_text = st.empty()

    status_text.markdown("<p style='text-align: center; font-size: 1.1rem;'>🔍 選んだ気持ちと状況をチェック中...！</p>", unsafe_allow_html=True)
    time.sleep(0.8)
    progress_bar.progress(35)

    status_text.markdown("<p style='text-align: center; font-size: 1.1rem;'>🗺️ 地域のイベント・居場所からぴったりの候補を探しています...！</p>", unsafe_allow_html=True)
    time.sleep(0.8)
    progress_bar.progress(75)

    status_text.markdown("<p style='text-align: center; font-size: 1.1rem;'>🎁 もうすぐ完成！処方箋を仕上げています...！</p>", unsafe_allow_html=True)
    time.sleep(0.8)
    progress_bar.progress(100)

    status_text.markdown("<p style='text-align: center; font-size: 1.2rem; font-weight: bold;'>🎉 できました！！</p>", unsafe_allow_html=True)
    time.sleep(0.8)

    st.session_state.active_view = "prescription_result"
    st.rerun()

# ==========================================
# 画面A-3：つながり処方箋（結果画面）
# ==========================================
elif st.session_state.active_view == "prescription_result":
    rx = st.session_state.rx_result
    if not rx:
        st.session_state.active_view = "prescription"
        st.rerun()

    st.subheader("📜 あなたへの「つながり処方箋」")
    with st.container(border=True):
        st.markdown(f"**選んだ気持ち：** {'、'.join(rx['feelings']) if rx['feelings'] else '未選択'}")
        st.markdown(f"**今の困りごと：** {'、'.join(rx['troubles']) if rx['troubles'] else '未選択'}")
        st.markdown(f"**やってみたいこと：** {'、'.join(rx['actions']) if rx['actions'] else '未選択'}")
        st.markdown(f"**居場所カード：** `{rx['place']}`")
        st.markdown(f"**目指すつながり：** {'、'.join(rx['connections']) if rx['connections'] else '未選択'}")

    if st.button("🔄 カードを選び直してもう一度診断する", use_container_width=True):
        st.session_state.active_view = "prescription"
        st.rerun()

    st.divider()

    all_events = supabase.table("events").select("*").order("id", desc=True).execute().data

    scored_events = []
    for ev in all_events:
        place_match = ev.get("place_type") == rx["place"]
        ev_tags = set(ev.get("target_tags") or [])
        matched_tags = [t for t in (rx["feelings"] + rx["troubles"] + rx["actions"] + rx["connections"]) if t in ev_tags]
        score = (5 if place_match else 0) + len(matched_tags)
        if score > 0:
            scored_events.append((score, place_match, matched_tags, ev))

    scored_events.sort(key=lambda x: x[0], reverse=True)

    if scored_events:
        st.success(f"あなたのカードに合うイベントが **{len(scored_events)}件** 見つかりました！（おすすめ順）")
        display_list = scored_events
    else:
        st.info(f"現在「{rx['place']}」や選んだカードに一致する登録イベントはまだありませんが、代わりに開催中の地域イベントをご紹介します。")
        display_list = [(0, False, [], ev) for ev in all_events[:3]]

    for score, place_match, matched_tags, ev in display_list:
        with st.container(border=True):
            st.markdown(f"#### {ev['title']}")
            if ev.get("place_type"):
                st.markdown(f"`{ev.get('place_type')}` `{ev.get('category', '')}`")
            if matched_tags or place_match:
                points = ([ev["place_type"]] if place_match else []) + matched_tags
                st.success("✨ あなたにぴったりのポイント： " + " / ".join(points))
            if ev.get("image_url"):
                st.image(ev["image_url"], use_container_width=True)
            st.write(f"🗓️ **開催日時：** {ev.get('date', '日時未定')}")
            st.write(f"💰 **参加費：** {ev.get('fee') or '未設定（無料・現地確認）'}")
            st.write(f"📝 **イベントの説明：** {ev.get('desc', '')}")
            render_apply_method(ev.get("apply_method"))

            if ev.get("lat") and ev.get("lon"):
                gmap_url = f"https://www.google.com/maps/search/?api=1&query={ev['lat']},{ev['lon']}"
                st.link_button("🗺️ 開催場所をGoogleマップで見る", gmap_url)

            if current_user:
                with st.expander("📔 このイベントを「つながり手帳」に記録する"):
                    with st.form(key=f"rx_log_{ev['id']}", clear_on_submit=True):
                        log_date = st.date_input("参加日", value=datetime.date.today())
                        log_imp = st.text_area("感想・メモ", placeholder="例：初めてだったけど皆さん優しくて楽しかったです！")
                        log_photo = st.file_uploader("写真（任意）", type=["png", "jpg", "jpeg"], key=f"rx_photo_{ev['id']}")
                        if st.form_submit_button("つながり手帳に保存する", type="primary"):
                            photo_b64 = None
                            if log_photo is not None:
                                photo_b64 = base64.b64encode(log_photo.getvalue()).decode("utf-8")
                            supabase.table("event_logs").insert({
                                "user_id": current_user.id,
                                "event_id": ev["id"],
                                "event_title": ev["title"],
                                "joined_date": str(log_date),
                                "impression": log_imp.strip(),
                                "photo_base64": photo_b64,
                                "feeling_cards": rx["feelings"],
                            }).execute()
                            st.success("「つながり手帳」に記録しました！マイページからいつでも見返せます。")
            else:
                st.caption("※ログインすると、参加した記録をマイページの「つながり手帳」に残せます。")

# ==========================================
# 画面B：マイページ（ログイン・新規登録・最寄り駅設定・つながり手帳・自分の投稿管理）
# ==========================================
elif st.session_state.active_view == "mypage":
    if not current_user:
        st.subheader("アカウント登録・ログイン")
        auth_mode = st.radio("メニューを選択", ["はじめての方（新規登録）", "登録済みの方（ログイン）"], horizontal=True)

        if auth_mode == "はじめての方（新規登録）":
            with st.form("signup_form"):
                new_nick = st.text_input("ニックネーム（地域で表示される名前）", placeholder="例：あおぞら")
                new_station = st.text_input("最寄り駅（任意・地図に半径1kmの範囲を表示します）", placeholder="例：三軒茶屋駅")
                new_email = st.text_input("メールアドレス", placeholder="example@email.com")
                new_pass = st.text_input("パスワード（6文字以上）", type="password")
                if st.form_submit_button("アカウントを作成する", type="primary"):
                    if not new_nick.strip() or not new_email.strip() or len(new_pass) < 6:
                        st.warning("ニックネーム・メールアドレスを入力し、パスワードは6文字以上にしてください。")
                    else:
                        user_meta = {"nickname": new_nick.strip()}
                        if new_station.strip():
                            geo = geocode_place(new_station.strip())
                            if geo:
                                user_meta["station_name"] = new_station.strip()
                                user_meta["station_lat"] = geo[0]
                                user_meta["station_lon"] = geo[1]
                            else:
                                st.warning(f"「{new_station.strip()}」の場所が見つかりませんでした。登録後にマイページから設定できます。")
                        try:
                            res = supabase.auth.sign_up({
                                "email": new_email.strip(),
                                "password": new_pass,
                                "options": {"data": user_meta},
                            })
                            if res.session and res.user:
                                save_login_session(res.session, res.user)
                                st.session_state.active_view = "main"
                                st.toast("登録が完了しました！")
                                st.rerun()
                            else:
                                st.info("登録を受け付けました。ログイン画面からログインしてください。")
                        except Exception as e:
                            st.error(f"登録できませんでした：{e}")

        else:
            with st.form("login_form"):
                email = st.text_input("メールアドレス")
                password = st.text_input("パスワード", type="password")
                if st.form_submit_button("ログイン", type="primary"):
                    try:
                        res = supabase.auth.sign_in_with_password({
                            "email": email.strip(),
                            "password": password,
                        })
                        if res.session and res.user:
                            save_login_session(res.session, res.user)
                            st.session_state.active_view = "main"
                            st.toast("ログインしました！")
                            st.rerun()
                    except Exception:
                        st.error("メールアドレスまたはパスワードが正しくありません。")

    else:
        meta = current_user.user_metadata or {}
        nick = meta.get("nickname", "住民さん")
        station_name = meta.get("station_name", "")

        st.subheader(f"👤 {nick} さんのマイページ")
        st.write(f"登録メールアドレス：`{current_user.email}`")
        st.write(f"登録中の最寄り駅：`{station_name if station_name else '未設定'}`（地図に半径1kmを表示）")

        with st.expander("✏️ ニックネームを変更する"):
            with st.form("update_nick_form"):
                edited_nick = st.text_input("新しいニックネーム", value=nick)
                if st.form_submit_button("変更を保存"):
                    if edited_nick.strip():
                        updated = supabase.auth.update_user({"data": {"nickname": edited_nick.strip()}})
                        st.session_state["user"] = updated.user
                        if sid and sid in session_store:
                            session_store[sid]["user"] = updated.user
                        st.success("ニックネームを更新しました！")
                        st.rerun()

        with st.expander("🚉 最寄り駅を設定・変更する"):
            with st.form("update_station_form"):
                edited_station = st.text_input("最寄り駅名", value=station_name, placeholder="例：三軒茶屋駅、渋谷駅")
                if st.form_submit_button("最寄り駅を保存"):
                    if edited_station.strip():
                        geo = geocode_place(edited_station.strip())
                        if geo:
                            updated = supabase.auth.update_user({
                                "data": {
                                    "station_name": edited_station.strip(),
                                    "station_lat": geo[0],
                                    "station_lon": geo[1],
                                }
                            })
                            st.session_state["user"] = updated.user
                            if sid and sid in session_store:
                                session_store[sid]["user"] = updated.user
                            st.success(f"最寄り駅を「{edited_station.strip()}」に設定しました！地図に半径1kmの範囲が表示されます。")
                            st.rerun()
                        else:
                            st.error("駅が見つかりませんでした。「〇〇駅」のように駅名を付けて試してください。")
                    else:
                        st.warning("駅名を入力してください。")

        if st.button("🚪 ログアウト"):
            try:
                supabase.auth.sign_out()
            except Exception:
                pass
            clear_login_session()
            st.session_state.active_view = "main"
            st.rerun()

        st.divider()

        # つながり手帳セクション
        st.markdown("### 📔 つながり手帳（参加記録）")
        with st.expander("＋ 新しい参加記録を書く"):
            with st.form("manual_log_form", clear_on_submit=True):
                m_title = st.text_input("イベント名・行った場所", placeholder="例：駅前の地域交流カフェ")
                m_date = st.date_input("参加日", value=datetime.date.today())
                m_feelings = st.pills("参加したときの気持ち（任意）", FEELING_CARDS, selection_mode="multi", default=st.session_state.last_feelings)
                m_imp = st.text_area("感想・メモ", placeholder="例：お茶を飲みながら近所の方とお話できました。")
                m_photo = st.file_uploader("写真（任意）", type=["png", "jpg", "jpeg"])
                if st.form_submit_button("手帳に記録する", type="primary"):
                    if m_title.strip():
                        photo_b64 = None
                        if m_photo is not None:
                            photo_b64 = base64.b64encode(m_photo.getvalue()).decode("utf-8")
                        supabase.table("event_logs").insert({
                            "user_id": current_user.id,
                            "event_title": m_title.strip(),
                            "joined_date": str(m_date),
                            "impression": m_imp.strip(),
                            "photo_base64": photo_b64,
                            "feeling_cards": m_feelings or [],
                        }).execute()
                        st.success("つながり手帳に記録しました！")
                        st.rerun()
                    else:
                        st.warning("イベント名・行った場所を入力してください。")

        my_logs = (
            supabase.table("event_logs")
            .select("*")
            .eq("user_id", current_user.id)
            .order("joined_date", desc=True)
            .execute()
            .data
        )
        if not my_logs:
            st.write("まだ記録はありません。イベントに参加したらぜひ思い出を残してみましょう！")
        for lg in my_logs:
            with st.container(border=True):
                st.markdown(f"**{lg['event_title']}** （{lg['joined_date']}）")
                if lg.get("feeling_cards"):
                    st.caption("気持ち：" + " / ".join(lg["feeling_cards"]))
                if lg.get("impression"):
                    st.write(lg["impression"])
                if lg.get("photo_base64"):
                    st.image(base64.b64decode(lg["photo_base64"]), use_container_width=True)
                if st.button("🗑️ この記録を削除", key=f"del_log_{lg['id']}"):
                    supabase.table("event_logs").delete().eq("id", lg["id"]).execute()
                    st.toast("記録を削除しました。")
                    st.rerun()

        st.divider()

        st.markdown("### 💬 あなたが投稿した悩み・相談")
        my_posts = (
            supabase.table("posts")
            .select("*")
            .eq("user_id", current_user.id)
            .order("id", desc=True)
            .execute()
            .data
        )
        if not my_posts:
            st.write("まだ投稿した相談はありません。")
        for mp in my_posts:
            with st.container(border=True):
                status_label = "（非表示中）" if mp.get("is_hidden") else ""
                st.markdown(f"`{mp.get('tag', '相談')}` {status_label} ❤️ {mp.get('empathy', 0)}")
                st.write(mp["body"])
                if st.button("🗑️ この投稿を削除", key=f"del_post_{mp['id']}"):
                    supabase.table("posts").delete().eq("id", mp["id"]).execute()
                    st.toast("投稿を削除しました。")
                    st.rerun()

        st.divider()

        st.markdown("### 📍 あなたが登録した地域イベント")
        my_events = (
            supabase.table("events")
            .select("*")
            .eq("user_id", current_user.id)
            .order("id", desc=True)
            .execute()
            .data
        )
        if not my_events:
            st.write("まだ登録したイベントはありません。")
        for mev in my_events:
            with st.container(border=True):
                st.markdown(f"**{mev['title']}** `{mev.get('place_type') or mev.get('category', '')}`")
                st.write(f"🗓️ {mev.get('date', '日時未定')}")
                if st.button("🗑️ このイベントを削除", key=f"del_ev_{mev['id']}"):
                    supabase.table("events").delete().eq("id", mev["id"]).execute()
                    st.toast("イベントを削除しました。")
                    st.rerun()

# ==========================================
# 画面C：イベントを調べる（地域マップ・イベント一覧）
# ==========================================
elif st.session_state.active_view == "map":
    st.subheader("🗺️ イベントを調べる")

    categories = ["すべて", "お買い物・食", "学び・相談", "子育て・交流", "防災・安全"]
    selected_cat = st.selectbox("カテゴリで絞り込む", categories)

    query = supabase.table("events").select("*").order("id", desc=True)
    if selected_cat != "すべて":
        query = query.eq("category", selected_cat)
    events = query.execute().data

    meta = (current_user.user_metadata or {}) if current_user else {}
    st_lat = meta.get("station_lat")
    st_lon = meta.get("station_lon")
    st_name = meta.get("station_name")

    focused_ev = next(
        (ev for ev in events if ev["id"] == st.session_state.focused_event_id and ev.get("lat") and ev.get("lon")),
        None,
    )

    if focused_ev:
        center_lat, center_lon = float(focused_ev["lat"]), float(focused_ev["lon"])
        zoom_level = 16
        col_fc1, col_fc2 = st.columns([3, 1], vertical_alignment="center")
        with col_fc1:
            st.info(f"📍 地図上で表示中：**{focused_ev['title']}**")
        with col_fc2:
            if st.button("全体表示に戻す", use_container_width=True):
                st.session_state.focused_event_id = None
                st.rerun()
    elif st_lat and st_lon:
        center_lat, center_lon = float(st_lat), float(st_lon)
        zoom_level = 14
        st.caption(f"🚉 最寄り駅「{st_name}」から半径1kmのエリアを表示中（マイページで変更できます）")
    else:
        center_lat, center_lon = DEFAULT_LAT, DEFAULT_LON
        zoom_level = 14
        if current_user:
            st.caption("💡 マイページで「最寄り駅」を登録すると、駅を中心に半径1kmの範囲が表示されます。")

    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_level)

    if st_lat and st_lon:
        folium.Circle(
            location=[float(st_lat), float(st_lon)],
            radius=STATION_RADIUS_M,
            color="#3388ff",
            fill=True,
            fill_color="#3388ff",
            fill_opacity=0.1,
            tooltip=f"{st_name}から半径1km",
        ).add_to(m)
        folium.Marker(
            location=[float(st_lat), float(st_lon)],
            tooltip=f"最寄り駅：{st_name}",
            icon=folium.Icon(color="green", icon="home"),
        ).add_to(m)

    for ev in events:
        if ev.get("lat") and ev.get("lon"):
            gmap_url = f"https://www.google.com/maps/search/?api=1&query={ev['lat']},{ev['lon']}"
            popup_html = (
                f"<b>{ev['title']}</b><br>"
                f"{ev.get('date', '')}<br>"
                f"{ev.get('desc', '')}<br>"
                f"<a href='{gmap_url}' target='_blank'>🗺️ Googleマップで開く</a>"
            )
            is_focused = focused_ev is not None and ev["id"] == focused_ev["id"]
            folium.Marker(
                location=[ev["lat"], ev["lon"]],
                popup=folium.Popup(popup_html, max_width=250, show=is_focused),
                tooltip=ev["title"],
                icon=folium.Icon(color="red" if is_focused else "blue", icon="info-sign"),
            ).add_to(m)

    st_folium(
        m,
        height=400,
        use_container_width=True,
        returned_objects=[],
        key=f"main_map_{st.session_state.focused_event_id}",
    )

    st.divider()
    st.markdown("### 📋 イベント一覧")
    if not events:
        st.write("現在表示できるイベントはありません。")
    for ev in events:
        with st.container(border=True):
            badges = f"`{ev.get('category', '')}`"
            if ev.get("place_type"):
                badges += f" `{ev.get('place_type')}`"
            st.markdown(f"**{ev['title']}** {badges}")
            if ev.get("image_url"):
                st.image(ev["image_url"], use_container_width=True)
            st.write(f"🗓️ {ev.get('date', '日時未定')} ｜ 💰 {ev.get('fee') or '現地確認'}")
            st.write(ev.get("desc", ""))
            render_target_tags(ev.get("target_tags"))
            render_apply_method(ev.get("apply_method"))

            if ev.get("lat") and ev.get("lon"):
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    if st.button("📍 地図でピンを見る", key=f"focus_ev_{ev['id']}", use_container_width=True):
                        st.session_state.focused_event_id = ev["id"]
                        st.rerun()
                with col_b2:
                    gmap_url = f"https://www.google.com/maps/search/?api=1&query={ev['lat']},{ev['lon']}"
                    st.link_button("🗺️ Googleマップで見る", gmap_url, use_container_width=True)

# ==========================================
# 画面D-1：悩み・相談（一覧画面）
# ==========================================
elif st.session_state.active_view == "chat":
    st.subheader("💬 悩み・相談")

    col_f1, col_f2 = st.columns([3, 1], vertical_alignment="bottom")
    with col_f1:
        area_keyword = st.text_input("場所・エリアで絞り込む", placeholder="例：三軒茶屋、駅前、公園")
    with col_f2:
        if st.button("🔄 更新", use_container_width=True):
            st.rerun()

    posts = (
        supabase.table("posts")
        .select("*")
        .eq("is_hidden", False)
        .order("id", desc=True)
        .execute()
        .data
    )

    if area_keyword.strip():
        kw = area_keyword.strip().lower()
        posts = [
            p for p in posts
            if kw in (p.get("area") or "").lower() or kw in (p.get("body") or "").lower()
        ]

    if not posts:
        st.write("該当する相談はまだありません。")

    for p in posts:
        reply_rows = (
            supabase.table("replies")
            .select("id")
            .eq("post_id", p["id"])
            .execute()
            .data
        )
        reply_count = len(reply_rows)

        with st.container(border=True):
            place_label = p.get("area") or "場所未設定"
            st.markdown(f"`{p.get('tag', '相談')}` **{p.get('nickname', '匿名')}** さん（📍 {place_label}）")
            st.write(p["body"])

            c1, c2, c3 = st.columns([2, 2, 1])
            with c1:
                if st.button(f"💬 チャットを開く ({reply_count})", key=f"open_chat_{p['id']}", type="primary", use_container_width=True):
                    st.session_state.selected_post_id = p["id"]
                    st.session_state.active_view = "chat_detail"
                    st.rerun()
            with c2:
                if st.button(f"❤️ 応援 ({p.get('empathy', 0)})", key=f"emp_{p['id']}", use_container_width=True):
                    new_count = (p.get("empathy") or 0) + 1
                    supabase.table("posts").update({"empathy": new_count}).eq("id", p["id"]).execute()
                    st.rerun()
            with c3:
                if st.button("🚩 通報", key=f"rep_{p['id']}", help="通報して非表示にする", use_container_width=True):
                    supabase.table("posts").update({"is_hidden": True}, returning="minimal").eq("id", p["id"]).execute()
                    st.toast("投稿を非表示にし、管理者に報告しました。")
                    st.rerun()

# ==========================================
# 画面D-2：悩み・相談（LINE風チャット画面）
# ==========================================
elif st.session_state.active_view == "chat_detail":
    post_id = st.session_state.selected_post_id
    post_rows = supabase.table("posts").select("*").eq("id", post_id).execute().data if post_id else []
    if not post_rows:
        st.warning("相談が見つかりませんでした。")
        if st.button("相談一覧に戻る"):
            st.session_state.active_view = "chat"
            st.rerun()
    else:
        p = post_rows[0]
        place_label = p.get("area") or "場所未設定"
        st.subheader("💬 相談チャット")

        # 元の相談内容カード
        with st.container(border=True):
            st.markdown(f"`{p.get('tag', '相談')}` **{p.get('nickname', '匿名')}** さん（📍 {place_label}）")
            st.write(p["body"])

        # 返信をLINE風の吹き出しで表示
        replies = (
            supabase.table("replies")
            .select("*")
            .eq("post_id", p["id"])
            .order("id", desc=False)
            .execute()
            .data
        )

        if not replies:
            st.info("まだメッセージはありません。最初のやさしい返信を送ってみましょう！")
        else:
            bubbles_html = ['<div class="chat-wrap">']
            for r in replies:
                is_me = current_user is not None and r.get("user_id") == current_user.id
                safe_name = html.escape(r.get("nickname") or "匿名")
                safe_body = html.escape(r.get("body") or "").replace("\n", "<br>")
                if is_me:
                    bubbles_html.append(
                        f'<div class="chat-row-me">'
                        f'<div class="chat-name">{safe_name}</div>'
                        f'<div class="chat-bubble-me">{safe_body}</div>'
                        f'</div>'
                    )
                else:
                    bubbles_html.append(
                        f'<div class="chat-row-other">'
                        f'<div class="chat-name">{safe_name}</div>'
                        f'<div class="chat-bubble-other">{safe_body}</div>'
                        f'</div>'
                    )
            bubbles_html.append("</div>")
            st.markdown("".join(bubbles_html), unsafe_allow_html=True)

        # メッセージ送信欄
        if not current_user:
            st.warning("チャットに返信するにはログインが必要です。")
            if st.button("👤 ログイン画面を開く", type="primary"):
                st.session_state.active_view = "mypage"
                st.rerun()
        else:
            default_r_name = (current_user.user_metadata or {}).get("nickname", "住民さん")
            chat_msg = st.chat_input("やさしいメッセージを入力...")
            if chat_msg and chat_msg.strip():
                supabase.table("replies").insert({
                    "post_id": p["id"],
                    "user_id": current_user.id,
                    "nickname": default_r_name,
                    "body": chat_msg.strip(),
                }).execute()
                st.rerun()

# ==========================================
# 画面E：投稿
# ==========================================
elif st.session_state.active_view == "post":
    st.subheader("✍️ 投稿")

    if not current_user:
        st.warning("相談の投稿やイベントの登録を行うには、アカウント登録・ログインが必要です。")
        if st.button("👤 新規登録・ログイン画面を開く", type="primary"):
            st.session_state.active_view = "mypage"
            st.rerun()
    else:
        meta = current_user.user_metadata or {}
        default_nick = meta.get("nickname", "住民さん")
        default_station = meta.get("station_name", "")
        post_type = st.radio("投稿の種類を選んでください", ["💬 悩み・相談を投稿する", "📍 地図にイベントを登録する"], horizontal=True)

        if post_type == "💬 悩み・相談を投稿する":
            with st.form("new_post_form", clear_on_submit=True):
                tag = st.selectbox("種類", ["教えてほしい", "ちょっと聞いて", "おすそわけ・募集", "地域のよいこと"])
                area = st.text_input(
                    "場所・エリア（自由に入力できます）",
                    value=default_station,
                    placeholder="例：三軒茶屋駅周辺、世田谷公園の近く",
                )
                nickname = st.text_input("ニックネーム", value=default_nick)
                body = st.text_area("内容", placeholder="例：駅前のスーパー、今日は何時まで開いていますか？")

                if st.form_submit_button("投稿する", type="primary"):
                    if body.strip():
                        supabase.table("posts").insert({
                            "user_id": current_user.id,
                            "tag": tag,
                            "area": area.strip() or "地域",
                            "nickname": nickname.strip() or default_nick,
                            "body": body.strip(),
                            "empathy": 0,
                            "is_hidden": False,
                        }).execute()
                        st.toast("投稿しました！「悩み・相談」で確認できます。")
                        st.rerun()
                    else:
                        st.warning("内容を入力してください。")

        else:
            if "post_lat" not in st.session_state:
                st.session_state.post_lat = float(meta.get("station_lat") or DEFAULT_LAT)
                st.session_state.post_lon = float(meta.get("station_lon") or DEFAULT_LON)
                st.session_state.post_place_label = ""

            st.markdown("#### 📍 開催場所を選ぶ")
            col_s1, col_s2 = st.columns([3, 1], vertical_alignment="bottom")
            with col_s1:
                search_q = st.text_input("建物名・駅名・住所で検索", placeholder="例：世田谷区役所、三軒茶屋駅")
            with col_s2:
                if st.button("🔍 検索", use_container_width=True):
                    geo = geocode_place(search_q)
                    if geo:
                        st.session_state.post_lat = geo[0]
                        st.session_state.post_lon = geo[1]
                        st.session_state.post_place_label = geo[2]
                        st.rerun()
                    else:
                        st.warning("場所が見つかりませんでした。下の地図をタップして指定してください。")

            if st.session_state.post_place_label:
                st.caption(f"検索結果：{st.session_state.post_place_label}")

            st.caption("※下の地図をタップして赤いピンの位置を微調整することもできます。")
            post_m = folium.Map(
                location=[st.session_state.post_lat, st.session_state.post_lon],
                zoom_start=15,
            )
            folium.Marker(
                location=[st.session_state.post_lat, st.session_state.post_lon],
                tooltip="イベント開催場所",
                icon=folium.Icon(color="red", icon="pushpin"),
            ).add_to(post_m)

            post_map_data = st_folium(
                post_m,
                height=300,
                use_container_width=True,
                returned_objects=["last_clicked"],
                key="post_map",
            )

            if post_map_data and post_map_data.get("last_clicked"):
                clicked_lat = round(post_map_data["last_clicked"]["lat"], 6)
                clicked_lon = round(post_map_data["last_clicked"]["lng"], 6)
                if clicked_lat != st.session_state.post_lat or clicked_lon != st.session_state.post_lon:
                    st.session_state.post_lat = clicked_lat
                    st.session_state.post_lon = clicked_lon
                    st.session_state.post_place_label = ""
                    st.rerun()

            with st.form("new_event_form", clear_on_submit=True):
                ev_title = st.text_input("イベント名", placeholder="例：公園でおはなし会")
                ev_cat = st.selectbox("カテゴリ", ["お買い物・食", "学び・相談", "子育て・交流", "防災・安全"])
                ev_place_type = st.selectbox("居場所カードの種類（処方箋でマッチングされます）", PLACE_CARDS)
                ev_date = st.text_input("開催日時", placeholder="例：今週土曜 10:00〜11:30")
                ev_fee = st.text_input("参加費", placeholder="例：無料 / 大人500円・子ども無料")
                ev_apply = st.text_input(
                    "参加申し込み方法（Googleフォーム等のURLも書けます）",
                    placeholder="例：当日直接お越しください / https://forms.gle/...",
                )
                ev_img_url = st.text_input("イベント写真のURL（任意）", placeholder="https://...")
                col_lat, col_lon = st.columns(2)
                with col_lat:
                    ev_lat = st.number_input("緯度", value=float(st.session_state.post_lat), format="%.6f")
                with col_lon:
                    ev_lon = st.number_input("経度", value=float(st.session_state.post_lon), format="%.6f")
                ev_desc = st.text_area("詳細・持ち物など", placeholder="例：参加無料、申し込み不要です。")

                st.divider()
                st.markdown("#### 🎯 こんな人におすすめ！（任意・処方箋のマッチングに使われます）")
                ev_rec_feelings = st.pills("気持ち", POST_FEELING_CARDS, selection_mode="multi")
                ev_rec_troubles = st.pills("困りごと", POST_TROUBLE_CARDS, selection_mode="multi")
                ev_rec_actions = st.pills("行動", POST_ACTION_CARDS, selection_mode="multi")
                ev_rec_connections = st.pills("つながり", POST_CONNECTION_CARDS, selection_mode="multi")

                if st.form_submit_button("地図に登録する", type="primary"):
                    if ev_title.strip():
                        target_tags = (
                            (ev_rec_feelings or [])
                            + (ev_rec_troubles or [])
                            + (ev_rec_actions or [])
                            + (ev_rec_connections or [])
                        )
                        supabase.table("events").insert({
                            "user_id": current_user.id,
                            "title": ev_title.strip(),
                            "category": ev_cat,
                            "place_type": ev_place_type,
                            "date": ev_date.strip(),
                            "fee": ev_fee.strip(),
                            "apply_method": ev_apply.strip(),
                            "image_url": ev_img_url.strip() or None,
                            "lat": ev_lat,
                            "lon": ev_lon,
                            "desc": ev_desc.strip(),
                            "target_tags": target_tags,
                        }).execute()
                        st.toast("地図にイベントを登録しました！")
                        st.rerun()
                    else:
                        st.warning("イベント名を入力してください。")
