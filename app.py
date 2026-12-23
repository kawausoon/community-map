import re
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

# 右上のStreamlitメニュー非表示 ＆ つながり処方箋ボタンのデザイン調整（ベージュ・約2倍の太さ）
st.markdown("""
    <style>
    header[data-testid="stHeader"] {display: none;}
    .stAppDeployButton {display: none;}
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .st-key-rx_entry_btn button {
        min-height: 4.8rem !important;
        font-size: 1.1rem !important;
        font-weight: bold !important;
        background-color: #FDF4DC !important;
        border: 2px solid #E2CFA0 !important;
        color: #4A3B22 !important;
    }
    .st-key-rx_entry_btn button:hover {
        background-color: #F7E8C1 !important;
        border-color: #D4BC82 !important;
        color: #3A2D18 !important;
    }
    </style>
""", unsafe_allow_html=True)

# デフォルトの座標と半径（1km）
DEFAULT_LAT = 35.6475
DEFAULT_LON = 139.6555
STATION_RADIUS_M = 1000

# ==========================================
# 補助関数：場所検索 ＆ 申し込み方法（URLボタン化）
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

# ==========================================
# カード定義（つながり処方箋用）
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

# ==========================================
# ヘッダー表示（診断・ローディング・処方箋画面では非表示にして左上に戻るボタン）
# ==========================================
is_rx_flow = st.session_state.active_view in [
    "prescription",
    "prescription_loading",
    "prescription_result",
]

if is_rx_flow:
    if st.button("← 戻る", key="back_from_rx_small"):
        st.session_state.active_view = "main"
        st.rerun()
else:
    # 上段：タイトル
    st.title("🏘️ みんなの地域ひろば")
    st.caption("地域のイベント情報・ちょっとした相談・助け合いの場")

    # 中段：ログイン / マイページ
    if st.session_state.active_view == "mypage":
        if st.button("← みんなの広場に戻る", use_container_width=True):
            st.session_state.active_view = "main"
            st.rerun()
    else:
        if current_user:
            if st.button("👤 マイページ", use_container_width=True):
                st.session_state.active_view = "mypage"
                st.rerun()
        else:
            if st.button("👤 ログイン", type="primary", use_container_width=True):
                st.session_state.active_view = "mypage"
                st.rerun()

    # 下段：つながり処方箋（ベージュ・約2倍の太さ）
    if st.button("💊 つながり処方箋 -今のあなたは？-", use_container_width=True, key="rx_entry_btn"):
        st.session_state.active_view = "prescription"
        st.rerun()

    st.divider()

# ==========================================
# 画面A-1：つながり処方箋（診断フォーム・タップ選択式でキーボードが開かない）
# ==========================================
if st.session_state.active_view == "prescription":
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
    matched_events = [ev for ev in all_events if ev.get("place_type") == rx["place"]]

    if matched_events:
        st.success(f"「{rx['place']}」にぴったりのイベントが **{len(matched_events)}件** 見つかりました！")
        target_events = matched_events
    else:
        st.info(f"現在「{rx['place']}」に一致する登録イベントはまだありませんが、代わりに開催中の地域イベントをご紹介します。")
        target_events = all_events[:3]

    for ev in target_events:
        with st.container(border=True):
            st.markdown(f"#### {ev['title']}")
            if ev.get("place_type"):
                st.markdown(f"`{ev.get('place_type')}` `{ev.get('category', '')}`")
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
                            st.success(f"最寄り駅を「{edited_station.strip()}」に設定しました！地域マップに半径1kmの範囲が表示されます。")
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
                            photo_b64 = base64.b
