import uuid
import streamlit as st
import folium
from streamlit_folium import st_folium
from supabase import create_client, Client

# ページ設定
st.set_page_config(page_title="みんなの地域ひろば", page_icon="🏘️", layout="centered")

# 右上のStreamlitメニューを非表示にする
st.markdown("""
    <style>
    header[data-testid="stHeader"] {display: none;}
    .stAppDeployButton {display: none;}
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# サーバー側でログイン状態を保持するストア（リロードしても消えない）
@st.cache_resource
def get_session_store() -> dict:
    return {}

session_store = get_session_store()

# URLパラメータ（?sid=xxx）からログイン状態を復元
sid = st.query_params.get("sid")
if sid and sid in session_store and "user" not in st.session_state:
    saved = session_store[sid]
    st.session_state["access_token"] = saved["access_token"]
    st.session_state["refresh_token"] = saved["refresh_token"]
    st.session_state["user"] = saved["user"]

# Supabaseクライアント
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

# ログイン情報を保存する関数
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

# ログアウト時に情報を消去する関数
def clear_login_session():
    current_sid = st.query_params.get("sid")
    if current_sid and current_sid in session_store:
        session_store.pop(current_sid, None)
    st.query_params.clear()
    for k in ["access_token", "refresh_token", "user"]:
        st.session_state.pop(k, None)

# マイページの開閉状態管理
if "show_mypage" not in st.session_state:
    st.session_state.show_mypage = False

# ==========================================
# 上部ヘッダー（左：タイトル / 右：マイページアイコン）
# ==========================================
header_left, header_right = st.columns([3, 1], vertical_alignment="center")

with header_left:
    st.title("🏘️ みんなの地域ひろば")

with header_right:
    if st.session_state.show_mypage:
        if st.button("← 戻る", use_container_width=True):
            st.session_state.show_mypage = False
            st.rerun()
    else:
        if current_user:
            if st.button("👤 マイページ", use_container_width=True, help="マイページを開く"):
                st.session_state.show_mypage = True
                st.rerun()
        else:
            if st.button("🔑 ログイン", type="primary", use_container_width=True, help="ログイン・新規登録"):
                st.session_state.show_mypage = True
                st.rerun()

st.caption("地域のイベント情報・ちょっとした相談・助け合いの場")

# ==========================================
# パターンA：右上のアイコンが押されて「マイページ」が開いている状態
# ==========================================
if st.session_state.show_mypage:
    st.divider()
    if not current_user:
        st.subheader("アカウント登録・ログイン")
        auth_mode = st.radio("メニューを選択", ["はじめての方（新規登録）", "登録済みの方（ログイン）"], horizontal=True)

        if auth_mode == "はじめての方（新規登録）":
            with st.form("signup_form"):
                new_nick = st.text_input("ニックネーム（地域で表示される名前）", placeholder="例：あおぞら")
                new_email = st.text_input("メールアドレス", placeholder="example@email.com")
                new_pass = st.text_input("パスワード（6文字以上）", type="password")
                if st.form_submit_button("アカウントを作成する", type="primary"):
                    if not new_nick.strip() or not new_email.strip() or len(new_pass) < 6:
                        st.warning("ニックネーム・メールアドレスを入力し、パスワードは6文字以上にしてください。")
                    else:
                        try:
                            res = supabase.auth.sign_up({
                                "email": new_email.strip(),
                                "password": new_pass,
                                "options": {"data": {"nickname": new_nick.strip()}},
                            })
                            if res.session and res.user:
                                save_login_session(res.session, res.user)
                                st.session_state.show_mypage = False
                                st.toast("登録が完了しました！")
                                st.rerun()
                            else:
                                st.info("登録を受け付けました。ログイン画面からログインしてください。")
                        except Exception as e:
                            st.error(f"登録できませんでした（すでに登録済みのメールアドレスなどの可能性があります）：{e}")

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
                            st.session_state.show_mypage = False
                            st.toast("ログインしました！")
                            st.rerun()
                    except Exception:
                        st.error("メールアドレスまたはパスワードが正しくありません。")

    else:
        nick = (current_user.user_metadata or {}).get("nickname", "住民さん")
        st.subheader(f"👤 {nick} さんのマイページ")
        st.write(f"登録メールアドレス：`{current_user.email}`")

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

        if st.button("🚪 ログアウト"):
            try:
                supabase.auth.sign_out()
            except Exception:
                pass
            clear_login_session()
            st.session_state.show_mypage = False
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
                st.markdown(f"**{mev['title']}** `{mev.get('category', '')}`")
                st.write(f"🗓️ {mev.get('date', '日時未定')}")
                if st.button("🗑️ このイベントを削除", key=f"del_ev_{mev['id']}"):
                    supabase.table("events").delete().eq("id", mev["id"]).execute()
                    st.toast("イベントを削除しました。")
                    st.rerun()

# ==========================================
# パターンB：通常のメイン画面（3つのタブ）
# ==========================================
else:
    tab_map, tab_chat, tab_post = st.tabs([
        "🗺️ 地域マップ",
        "💬 悩み・相談",
        "✍️ 投稿する",
    ])

    # タブ1：地域マップ
    with tab_map:
        st.subheader("開催中の地域イベント・居場所")

        categories = ["すべて", "お買い物・食", "学び・相談", "子育て・交流", "防災・安全"]
        selected_cat = st.selectbox("カテゴリで絞り込む", categories)

        query = supabase.table("events").select("*").order("id", desc=True)
        if selected_cat != "すべて":
            query = query.eq("category", selected_cat)
        events = query.execute().data

        if "clicked_lat" not in st.session_state:
            st.session_state.clicked_lat = 35.6475
            st.session_state.clicked_lon = 139.6555
            st.session_state.has_clicked = False

        st.info("💡 新しいイベントを立てたい場所があれば、地図上をタップしてから「投稿する」タブを開いてください。")

        m = folium.Map(
            location=[st.session_state.clicked_lat, st.session_state.clicked_lon],
            zoom_start=15,
        )

        for ev in events:
            if ev.get("lat") and ev.get("lon"):
                gmap_url = f"https://www.google.com/maps/search/?api=1&query={ev['lat']},{ev['lon']}"
                popup_html = (
                    f"<b>{ev['title']}</b><br>"
                    f"{ev.get('date', '')}<br>"
                    f"{ev.get('desc', '')}<br>"
                    f"<a href='{gmap_url}' target='_blank'>🗺️ Googleマップで開く</a>"
                )
                folium.Marker(
                    location=[ev["lat"], ev["lon"]],
                    popup=folium.Popup(popup_html, max_width=250),
                    tooltip=ev["title"],
                    icon=folium.Icon(color="blue", icon="info-sign"),
                ).add_to(m)

        if st.session_state.has_clicked:
            folium.Marker(
                location=[st.session_state.clicked_lat, st.session_state.clicked_lon],
                tooltip="選択中の場所",
                icon=folium.Icon(color="red", icon="pushpin"),
            ).add_to(m)

        map_data = st_folium(m, width=700, height=400, returned_objects=["last_clicked"])

        if map_data and map_data.get("last_clicked"):
            new_lat = map_data["last_clicked"]["lat"]
            new_lon = map_data["last_clicked"]["lng"]
            if (new_lat != st.session_state.clicked_lat) or (new_lon != st.session_state.clicked_lon):
                st.session_state.clicked_lat = round(new_lat, 6)
                st.session_state.clicked_lon = round(new_lon, 6)
                st.session_state.has_clicked = True
                st.rerun()

        if st.session_state.has_clicked:
            st.success(f"📍 選択中の場所：緯度 {st.session_state.clicked_lat} / 経度 {st.session_state.clicked_lon}（「投稿する」タブでそのまま登録できます）")

        st.divider()
        st.markdown("### 📋 イベント一覧")
        if not events:
            st.write("現在表示できるイベントはありません。")
        for ev in events:
            with st.container(border=True):
                st.markdown(f"**{ev['title']}** `{ev.get('category', '')}`")
                st.write(f"🗓️ {ev.get('date', '日時未定')}")
                st.write(ev.get("desc", ""))
                if ev.get("lat") and ev.get("lon"):
                    gmap_url = f"https://www.google.com/maps/search/?api=1&query={ev['lat']},{ev['lon']}"
                    st.link_button("🗺️ Googleマップで場所・ルートを見る", gmap_url)

    # タブ2：悩み・相談
    with tab_chat:
        st.subheader("地域のちょっとした相談・つぶやき")

        col_f1, col_f2 = st.columns([3, 1])
        with col_f1:
            area_filter = st.selectbox(
                "エリアで絞り込む",
                ["すべてのエリア", "中央エリア", "北エリア", "南エリア", "東エリア", "西エリア"],
            )
        with col_f2:
            st.write("")
            if st.button("🔄 更新", use_container_width=True):
                st.rerun()

        post_query = (
            supabase.table("posts")
            .select("*")
            .eq("is_hidden", False)
            .order("id", desc=True)
        )
        if area_filter != "すべてのエリア":
            post_query = post_query.eq("area", area_filter)
        posts = post_query.execute().data

        if not posts:
            st.write("該当する相談はまだありません。")

        for p in posts:
            with st.container(border=True):
                st.markdown(f"`{p.get('tag', '相談')}` **{p.get('nickname', '匿名')}** さん（{p.get('area', '地域')}）")
                st.write(p["body"])

                c1, c2 = st.columns([2, 1])
                with c1:
                    if st.button(f"❤️ わかる・応援 ({p.get('empathy', 0)})", key=f"emp_{p['id']}"):
                        new_count = (p.get("empathy") or 0) + 1
                        supabase.table("posts").update({"empathy": new_count}).eq("id", p["id"]).execute()
                        st.rerun()
                with c2:
                    if st.button("🚩 通報", key=f"rep_{p['id']}"):
                        supabase.table("posts").update({"is_hidden": True}, returning="minimal").eq("id", p["id"]).execute()
                        st.toast("投稿を非表示にし、管理者に報告しました。")
                        st.rerun()

                replies = (
                    supabase.table("replies")
                    .select("*")
                    .eq("post_id", p["id"])
                    .order("id", desc=False)
                    .execute()
                    .data
                )
                if replies:
                    for r in replies:
                        st.info(f"↳ **{r.get('nickname', '匿名')}**：{r['body']}")

                with st.expander("💬 返信を書く"):
                    if not current_user:
                        st.warning("返信を書くには右上の「👤 ログイン」からログインしてください。")
                    else:
                        default_r_name = (current_user.user_metadata or {}).get("nickname", "住民さん")
                        with st.form(key=f"reply_form_{p['id']}", clear_on_submit=True):
                            r_name = st.text_input("お名前", value=default_r_name)
                            r_body = st.text_input("やさしい返信メッセージ")
                            if st.form_submit_button("返信を送信"):
                                if r_body.strip():
                                    supabase.table("replies").insert({
                                        "post_id": p["id"],
                                        "user_id": current_user.id,
                                        "nickname": r_name.strip() or default_r_name,
                                        "body": r_body.strip(),
                                    }).execute()
                                    st.rerun()

    # タブ3：投稿する
    with tab_post:
        if not current_user:
            st.warning("相談の投稿やイベントの登録を行うには、アカウント登録・ログインが必要です。")
            if st.button("👤 新規登録・ログイン画面を開く", type="primary"):
                st.session_state.show_mypage = True
                st.rerun()
        else:
            default_nick = (current_user.user_metadata or {}).get("nickname", "住民さん")
            post_type = st.radio("投稿の種類を選んでください", ["💬 悩み・相談を投稿する", "📍 地図にイベントを登録する"], horizontal=True)

            if post_type == "💬 悩み・相談を投稿する":
                with st.form("new_post_form", clear_on_submit=True):
                    tag = st.selectbox("種類", ["教えてほしい", "ちょっと聞いて", "おすそわけ・募集", "地域のよいこと"])
                    area = st.selectbox("エリア", ["中央エリア", "北エリア", "南エリア", "東エリア", "西エリア"])
                    nickname = st.text_input("ニックネーム", value=default_nick)
                    body = st.text_area("内容", placeholder="例：駅前のスーパー、今日は何時まで開いていますか？")

                    if st.form_submit_button("投稿する", type="primary"):
                        if body.strip():
                            supabase.table("posts").insert({
                                "user_id": current_user.id,
                                "tag": tag,
                                "area": area,
                                "nickname": nickname.strip() or default_nick,
                                "body": body.strip(),
                                "empathy": 0,
                                "is_hidden": False,
                            }).execute()
                            st.success("投稿しました！「悩み・相談」タブで確認できます。")
                        else:
                            st.warning("内容を入力してください。")

            else:
                st.caption("※「地域マップ」タブで地図をタップすると、下の緯度・経度が自動で入ります。")
                with st.form("new_event_form", clear_on_submit=True):
                    ev_title = st.text_input("イベント名", placeholder="例：公園でおはなし会")
                    ev_cat = st.selectbox("カテゴリ", ["お買い物・食", "学び・相談", "子育て・交流", "防災・安全"])
                    ev_date = st.text_input("開催日時", placeholder="例：今週土曜 10:00〜11:30")
                    col_lat, col_lon = st.columns(2)
                    with col_lat:
                        ev_lat = st.number_input("緯度", value=float(st.session_state.clicked_lat), format="%.6f")
                    with col_lon:
                        ev_lon = st.number_input("経度", value=float(st.session_state.clicked_lon), format="%.6f")
                    ev_desc = st.text_area("詳細・持ち物など", placeholder="例：参加無料、申し込み不要です。")

                    if st.form_submit_button("地図に登録する", type="primary"):
                        if ev_title.strip():
                            supabase.table("events").insert({
                                "user_id": current_user.id,
                                "title": ev_title.strip(),
                                "category": ev_cat,
                                "date": ev_date.strip(),
                                "lat": ev_lat,
                                "lon": ev_lon,
                                "desc": ev_desc.strip(),
                            }).execute()
                            st.session_state.has_clicked = False
                            st.success("地図にイベントを登録しました！「地域マップ」タブで確認できます。")
                        else:
                            st.warning("イベント名を入力してください。")
