import streamlit as st
import folium
from streamlit_folium import st_folium
from supabase import create_client, Client

# ページ設定（スマホで見やすいレイアウト）
st.set_page_config(page_title="みんなの地域ひろば", page_icon="icon.jpg", layout="centered")


# Supabase接続
@st.cache_resource
def init_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

supabase = init_supabase()

st.title("🏘️ みんなの地域ひろば")
st.caption("地域のイベント情報・ちょっとした相談・助け合いの場")

# 全年齢向けのホーム画面追加ガイド（折りたたみ式）
with st.expander("📱 スマホのホーム画面にアイコンを追加する方法"):
    st.markdown("""
    毎回URLを開かずに、普通のアプリのように1タップで開けるようになります。

    * **iPhone（Safari）の場合：**
      1. 画面下の **共有ボタン（四角から上矢印が出ているマーク）** を押す
      2. 下にスクロールして **「ホーム画面に追加」** を押す
      3. 右上の **「追加」** を押す
    * **Android（Chrome）の場合：**
      1. 画面右上の **「︙」（点が3つ並んだボタン）** を押す
      2. **「ホーム画面に追加」**（または「アプリをインストール」）を押す
      3. **「追加」** を押す
「ホーム画面に追加」を押すと王冠マークのアイコンが表示されますので、そのまま「追加」を押してください。
    """)

# 3つのタブ構成
tab_map, tab_chat, tab_post = st.tabs(["🗺️ 地域マップ", "💬 悩み・相談", "✍️ 投稿する"])

# ==========================================
# タブ1：地域マップ（タップで場所指定＋イベント一覧）
# ==========================================
with tab_map:
    st.subheader("開催中の地域イベント・居場所")

    categories = ["すべて", "お買い物・食", "学び・相談", "子育て・交流", "防災・安全"]
    selected_cat = st.selectbox("カテゴリで絞り込む", categories)

    query = supabase.table("events").select("*").order("id", desc=True)
    if selected_cat != "すべて":
        query = query.eq("category", selected_cat)
    events = query.execute().data

    # タップされた座標を保持する初期化
    if "clicked_lat" not in st.session_state:
        st.session_state.clicked_lat = 35.6475
        st.session_state.clicked_lon = 139.6555
        st.session_state.has_clicked = False

    st.info("💡 新しいイベントを立てたい場所があれば、地図上をタップしてから「投稿する」タブを開いてください。")

    m = folium.Map(
        location=[st.session_state.clicked_lat, st.session_state.clicked_lon],
        zoom_start=15,
    )

    # 登録済みイベントのピン
    for ev in events:
        if ev.get("lat") and ev.get("lon"):
            popup_html = f"<b>{ev['title']}</b><br>{ev.get('date', '')}<br>{ev.get('desc', '')}"
            folium.Marker(
                location=[ev["lat"], ev["lon"]],
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=ev["title"],
                icon=folium.Icon(color="blue", icon="info-sign"),
            ).add_to(m)

    # ユーザーがタップした仮ピン（赤色）
    if st.session_state.has_clicked:
        folium.Marker(
            location=[st.session_state.clicked_lat, st.session_state.clicked_lon],
            tooltip="選択中の場所",
            icon=folium.Icon(color="red", icon="pushpin"),
        ).add_to(m)

    # 地図の表示とタップ座標の取得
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

# ==========================================
# タブ2：悩み・相談（エリア絞り込み・共感・返信・通報）
# ==========================================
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

            # 返信一覧の表示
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

            # 返信フォーム
            with st.expander("💬 返信を書く"):
                with st.form(key=f"reply_form_{p['id']}", clear_on_submit=True):
                    r_name = st.text_input("お名前（任意）", value="通りすがりの住民")
                    r_body = st.text_input("やさしい返信メッセージ")
                    if st.form_submit_button("返信を送信"):
                        if r_body.strip():
                            supabase.table("replies").insert({
                                "post_id": p["id"],
                                "nickname": r_name.strip() or "匿名",
                                "body": r_body.strip(),
                            }).execute()
                            st.rerun()

# ==========================================
# タブ3：投稿する（相談の投稿 ＆ 地図イベント登録）
# ==========================================
with tab_post:
    post_type = st.radio("投稿の種類を選んでください", ["💬 悩み・相談を投稿する", "📍 地図にイベントを登録する"], horizontal=True)

    if post_type == "💬 悩み・相談を投稿する":
        with st.form("new_post_form", clear_on_submit=True):
            tag = st.selectbox("種類", ["教えてほしい", "ちょっと聞いて", "おすそわけ・募集", "地域のよいこと"])
            area = st.selectbox("エリア", ["中央エリア", "北エリア", "南エリア", "東エリア", "西エリア"])
            nickname = st.text_input("ニックネーム（本名は書かないでください）", value="匿名さん")
            body = st.text_area("内容", placeholder="例：駅前のスーパー、今日は何時まで開いていますか？")

            if st.form_submit_button("投稿する", type="primary"):
                if body.strip():
                    supabase.table("posts").insert({
                        "tag": tag,
                        "area": area,
                        "nickname": nickname.strip() or "匿名さん",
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
                    st.success("イベントを地図に登録しました！")
