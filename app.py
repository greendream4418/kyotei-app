import streamlit as st
import pandas as pd
import numpy as np
import requests
from bs4 import BeautifulSoup
import re
import datetime

st.set_page_config(
    page_title="競艇AI リアルタイム公式データ同期システム",
    page_icon="🚤",
    layout="wide"
)

st.title("🚤 競艇AI 公式データ完全連動・結果照合システム")
st.caption("本日開催場自動抽出 / BOATRACE公式データ同期 / 確定結果・自動的中判定")

# 全国24競艇場マスターデータ
STADIUM_DATABASE = {
    "01": {"name": "桐生", "イン強さ": "中", "特徴": "標高が高くモーターパワーが出にくい。冬〜春は赤城おろし（強風）で波乱度UP。"},
    "02": {"name": "戸田", "イン強さ": "弱", "特徴": "全国屈指のイン難所。1マークが狭く叩き・まくりが決まりやすい。"},
    "03": {"name": "江戸川", "イン強さ": "弱", "特徴": "唯一の河川コース。潮の満ち引きと風で波が激しく波乱率最高峰。"},
    "04": {"name": "平和島", "イン強さ": "弱", "特徴": "1マークの斜め幅が広くインの旋回が膨らみやすい。差し・まくり差しが決まる高配当場。"},
    "05": {"name": "多摩川", "イン強さ": "中", "特徴": "日本一の静水面。モーターの絶対的伸び足と展示タイムがダイレクトに結果に出る。"},
    "06": {"name": "浜名湖", "イン強さ": "中", "特徴": "広大な水面でスピード戦。風の影響を受けやすく風向で有利コースが激変。"},
    "07": {"name": "蒲郡", "イン強さ": "強", "特徴": "ナイター専用。静水面でスピード戦になりやすく、インと2・3コースの軸が安定。"},
    "08": {"name": "常滑", "イン強さ": "強", "特徴": "伊勢湾からの風影響あり。基本的にはイン有利だが強風時は差しまくりが決まる。"},
    "09": {"name": "津", "イン強さ": "中", "特徴": "風向きが激しく変わる難所。鈴鹿おろし（強風）の日はイン不穏で波乱傾向。"},
    "10": {"name": "三国", "イン強さ": "強", "特徴": "1マークの幅が広くインが思い切りマイペースで回れる。本命決着多め。"},
    "11": {"name": "びわこ", "イン強さ": "弱", "特徴": "標高が高くキャビテーションが起きやすい。1マークが独特で外からの差し・まくり強烈。"},
    "12": {"name": "住之江", "イン強さ": "強", "特徴": "競艇の聖地。工業用水で硬い水面。インの逃げ率が高く本命・中穴が中心。"},
    "13": {"name": "尼崎", "イン強さ": "強", "特徴": "水質は淡水で走りやすい静水面。イン逃げとセンターからのスピード攻めが交錯。"},
    "14": {"name": "鳴門", "イン強さ": "弱", "特徴": "1マークが狭くインが難しい。小鳴門海峡の潮の影響を受け、カドまくりが決まりやすい。"},
    "15": {"name": "丸亀", "イン強さ": "強", "特徴": "ナイター開催。潮の満ち引きがあり、満潮時はイン有利・干潮時はまくり決まる。"},
    "16": {"name": "児島", "イン強さ": "強", "特徴": "瀬戸内海の海水。潮位差が大きく満潮時はイン・干潮時はセンター・外目の差し。"},
    "17": {"name": "宮島", "イン強さ": "中", "特徴": "潮位差が最大4m。満潮時はうねりが発生しイン有利、干潮時は1マーク旋回速度UPでまくり。"},
    "18": {"name": "徳山", "イン強さ": "超強", "特徴": "全国トップクラスのイン勝率。風が穏やかな日は1コース固定でガチガチ決着。"},
    "19": {"name": "下関", "イン強さ": "強", "特徴": "海水のナイター。満潮時のイン逃げ信頼度は絶大。風が吹くと穴目発生。"},
    "20": {"name": "若松", "イン強さ": "強", "特徴": "洞海湾の奥に位置。比較的静水面でインが強く、2着・3着に外枠が絡む中穴構造。"},
    "21": {"name": "芦屋", "イン強さ": "超強", "特徴": "モーニングレースの代表格。企画レースが多くイン勝率が非常に高い。"},
    "22": {"name": "福岡", "イン強さ": "弱", "特徴": "独特なうねりが発生する超難所。1マークで1コースが流れやすく差し・まくり差しが決まる。"},
    "23": {"name": "唐津", "イン強さ": "強", "特徴": "水面が広くスピード戦可能。モーニングでインが強いが、強風時はダッシュ勢が全まくり。"},
    "24": {"name": "大村", "イン強さ": "超強", "特徴": "発祥地。全国一のイン勝率（約65〜70%）。基本は1頭軸で点数を絞るのが鉄則。"}
}

date_str = datetime.datetime.now().strftime("%Y%m%d")

# --- 本日開催されている競艇場のみを動的スクレイピング取得 ---
@st.cache_data(ttl=300)
def fetch_today_holding_stadiums(hd):
    headers = {"User-Agent": "Mozilla/5.0"}
    index_url = f"https://www.boatrace.jp/owpc/pc/race/index?hd={hd}"
    active_stadiums = []
    
    try:
        res = requests.get(index_url, headers=headers, timeout=5)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, 'html.parser')
            # 開催場のリンク（jcdパラメータ）を抽出
            links = soup.find_all("a", href=re.compile(r'jcd=\d{2}'))
            found_jcds = set()
            for a in links:
                m = re.search(r'jcd=(\d{2})', a['href'])
                if m:
                    found_jcds.add(m.group(1))
            
            for jcd in sorted(list(found_jcds)):
                if jcd in STADIUM_DATABASE:
                    active_stadiums.append(f"{jcd}# {STADIUM_DATABASE[jcd]['name']}")
    except:
        pass
        
    # 自動取得できなかった場合のセーフティ（全場フォールバック）
    if not active_stadiums:
        active_stadiums = [f"{k}# {v['name']}" for k, v in STADIUM_DATABASE.items()]
        
    return active_stadiums

# サイドバー設定
st.sidebar.header("🎯 レース選択")
holding_stadiums = fetch_today_holding_stadiums(date_str)
selected_stadium = st.sidebar.selectbox("本日開催中の競艇場を選択", holding_stadiums)
stadium_code = selected_stadium.split("#")[0]
race_num = st.sidebar.slider("レース番号 (R)", 1, 12, 1)
tide_state = st.sidebar.selectbox("潮の状況", ["大潮/中潮（満潮）", "大潮/中潮（干潮）", "小潮/長潮（潮変化小）"])


# --- BOATRACE公式から本物の出走表データ・展示データを取得 ---
@st.cache_data(ttl=30)
def fetch_official_race_data(jcd, rno, hd):
    headers = {"User-Agent": "Mozilla/5.0"}
    racelist_url = f"https://www.boatrace.jp/owpc/pc/race/racelist?rno={rno}&jcd={jcd}&hd={hd}"
    beforeinfo_url = f"https://www.boatrace.jp/owpc/pc/race/beforeinfo?rno={rno}&jcd={jcd}&hd={hd}"
    
    racers = []
    weather_info = {"風速": 2.0}
    
    try:
        res_list = requests.get(racelist_url, headers=headers, timeout=8)
        if res_list.status_code == 200:
            soup_list = BeautifulSoup(res_list.text, 'html.parser')
            tbodies = soup_list.find_all("tbody", class_="is-fs12")
            
            for idx, tbody in enumerate(tbodies[:6]):
                pit = idx + 1
                name_ele = tbody.find("div", class_="is-name")
                name = name_ele.find("a").text.strip().replace("\u3000", " ") if name_ele and name_ele.find("a") else f"艇番{pit}"
                
                text_all = tbody.text
                win_rates = re.findall(r'\d+\.\d+', text_all)
                
                national_win = float(win_rates[0]) if len(win_rates) >= 1 else 5.00
                national_2ren = float(win_rates[1]) if len(win_rates) >= 2 else 30.0
                local_win = float(win_rates[2]) if len(win_rates) >= 3 else national_win
                
                st_avg = 0.15
                st_matches = re.findall(r'F?\d\.\d{2}', text_all)
                for st_m in st_matches:
                    if not st_m.startswith("F") and float(st_m.replace("F","")) < 0.30:
                        st_avg = float(st_m)
                        break

                racers.append({
                    "艇番": pit,
                    "選手名": name,
                    "全国勝率": national_win,
                    "2連対率": national_2ren,
                    "当地勝率": local_win,
                    "平均ST": st_avg,
                    "展示タイム": 6.70,
                    "モーター2連勝率": 30.0
                })

        res_before = requests.get(beforeinfo_url, headers=headers, timeout=8)
        if res_before.status_code == 200:
            soup_before = BeautifulSoup(res_before.text, 'html.parser')
            weather_ele = soup_before.find("div", class_="weather1")
            if weather_ele:
                w_match = re.search(r'風速\s*(\d+)m', weather_ele.text)
                if w_match:
                    weather_info["風速"] = float(w_match.group(1))

            b_tbodies = soup_before.find_all("tbody", class_="is-pne")
            for idx, tbody in enumerate(b_tbodies[:6]):
                if idx < len(racers):
                    tds = tbody.find_all("td")
                    for td in tds:
                        t_txt = td.text.strip()
                        if re.match(r'6\.\d{2}', t_txt):
                            racers[idx]["展示タイム"] = float(t_txt)
                            break
    except Exception as e:
        st.error(f"公式データの読み込み中にエラーが発生しました: {e}")

    return racers, weather_info


# --- BOATRACE公式から確定レース結果・払戻金を抽出 ---
def fetch_official_race_result(jcd, rno, hd):
    result_url = f"https://www.boatrace.jp/owpc/pc/race/raceresult?rno={rno}&jcd={jcd}&hd={hd}"
    headers = {"User-Agent": "Mozilla/5.0"}
    
    try:
        res = requests.get(result_url, headers=headers, timeout=8)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, 'html.parser')
            
            # 着順テーブルの抽出（is-pneクラス等の着順一覧）
            rank_tbody = soup.find("tbody", class_="is-pne")
            ranks = []
            if rank_tbody:
                rows = rank_tbody.find_all("tr")
                for r in rows:
                    cols = r.find_all("td")
                    if len(cols) >= 3:
                        rank_txt = cols[0].text.strip()
                        pit_txt = cols[1].text.strip()
                        if rank_txt.isdigit() and pit_txt.isdigit():
                            ranks.append((int(rank_txt), pit_txt))
            
            ranks.sort(key=lambda x: x[0])
            
            # 1着〜3着の決定
            if len(ranks) >= 3:
                sanren_order = f"{ranks[0][1]}-{ranks[1][1]}-{ranks[2][1]}"
                
                # 払戻金テーブルから3連単払戻を抽出
                payout_txt = "-"
                payout_tables = soup.find_all("table", class_=re.compile(r'is-w495|is-tbl'))
                for tbl in payout_tables:
                    if "３連単" in tbl.text:
                        pay_match = re.search(r'￥[\d,]+', tbl.text)
                        if pay_match:
                            payout_txt = pay_match.group(0)
                            break
                
                # 決まり手の抽出
                kimarite = "-"
                kimarite_td = soup.find("td", class_="is-kimarite")
                if kimarite_td:
                    kimarite = kimarite_td.text.strip()

                return {
                    "status": "確定",
                    "着順": sanren_order,
                    "3連単払戻": payout_txt,
                    "決まり手": kimarite
                }
    except Exception as e:
        pass

    return {
        "status": "未確定 / レース前",
        "着順": "-",
        "3连単払戻": "-",
        "決まり手": "-"
    }


# --- AIスコア計算ロジック ---
def calculate_ai_scores(df_racers, stadium_code, tide, wind_speed):
    stadium_info = STADIUM_DATABASE[stadium_code]
    base_scores = []
    
    for idx, row in df_racers.iterrows():
        pit = row["艇番"]
        score = (row["全国勝率"] * 12) + (row["2連対率"] * 0.4) + ((0.20 - row["平均ST"]) * 100) + (row["モーター2連勝率"] * 0.3)
        
        if pit == 1:
            if stadium_info["イン強さ"] == "超強": score += 25
            elif stadium_info["イン強さ"] == "強": score += 15
            elif stadium_info["イン強さ"] == "弱": score -= 20
            if "満潮" in tide: score += 10
        elif pit in [2, 3, 4]:
            if stadium_info["イン強さ"] == "弱": score += 15
            if "干潮" in tide: score += 10
            if wind_speed >= 4: score += 12
            
        base_scores.append(max(5.0, score))

    total = sum(base_scores) if sum(base_scores) > 0 else 1
    return [round((s / total) * 100, 1) for s in base_scores]


# --- メイン処理 ---
if st.button("🚀 公式データを取得して予想＆結果照合を実行", type="primary"):
    with st.spinner(f"BOATRACE公式から {selected_stadium} {race_num}R の最新情報を読み込み中..."):
        racers, weather = fetch_official_race_data(stadium_code, race_num, date_str)
        
        if not racers:
            st.error("指定のレースデータが読み込めませんでした。")
        else:
            df = pd.DataFrame(racers)
            stadium_info = STADIUM_DATABASE[stadium_code]
            r_name = {row["艇番"]: f"{row['艇番']}号艇({row['選手名']})" for _, row in df.iterrows()}

            df["AI1着予測確率(%)"] = calculate_ai_scores(df, stadium_code, tide_state, weather["風速"])

            st.success("BOATRACE公式データの読み込みが完了しました！")

            # --- 公式出走表 ---
            st.subheader(f"🏟️ {stadium_info['name']} {race_num}R 出走表 ＆ AI分析")
            st.dataframe(
                df[["艇番", "選手名", "AI1着予測確率(%)", "全国勝率", "2連対率", "当地勝率", "平均ST", "展示タイム"]],
                use_container_width=True
            )

            # --- 買い目選定 ---
            st.subheader("🎯 AI予想買い目 ＆ 的中自信度")
            r1_prob = df.iloc[0]["AI1着予測確率(%)"]
            r3_prob = df.iloc[2]["AI1着予測確率(%)"] if len(df) >= 3 else 0
            r4_prob = df.iloc[3]["AI1着予測確率(%)"] if len(df) >= 4 else 0

            raw_buys = []
            if r1_prob >= 55.0 and stadium_info["イン強さ"] in ["超強", "強"]:
                cat = "🟢 【安定レース】"
                confidence = min(98, int(r1_prob + 30))
                raw_buys = ["1-2-3", "1-3-2", "1-2-4"]
            elif 30.0 <= r1_prob < 55.0:
                cat = "🟡 【中穴レース】"
                confidence = int(r1_prob + 20)
                raw_buys = ["1-3-4", "3-1-4", "1-4-3", "3-4-1"]
            else:
                cat = "🔴 【万舟・穴狙いレース】"
                confidence = int(max(r3_prob, r4_prob) + 20)
                raw_buys = ["3-4-5", "4-3-5", "3-5-4"]

            col1, col2 = st.columns(2)
            col1.markdown(f"### レース判定: {cat}")
            col1.metric("🔥 AI的中自信度", f"{confidence} %")
            
            with col2:
                st.markdown("#### 🎯 **推奨買い目**")
                for b in raw_buys:
                    parts = b.split("-")
                    formatted = " ➔ ".join([f"{r_name[int(p)]}" for p in parts])
                    st.write(f"🔹 **{formatted}** ({b})")

            # --- レース確定結果 ＆ 自動照合 ---
            st.markdown("---")
            st.subheader("🏁 レース確定結果 ＆ 自動的中判定")
            
            result_data = fetch_official_race_result(stadium_code, race_num, date_str)
            
            col_r1, col_r2, col_r3, col_r4 = st.columns(4)
            col_r1.metric("ステータス", result_data["status"])
            col_r2.metric("確定3連単着順", result_data["着順"])
            col_r3.metric("3連単払戻金", result_data["3連単払戻"])
            col_r4.metric("決まり手", result_data["決まり手"])

            if result_data["status"] == "確定":
                if result_data["着順"] in raw_buys:
                    st.balloons()
                    st.success(f"🎉 **【的中！】** AI予想の買い目（{result_data['着順']}）が的中しました！ 払戻金: {result_data['3連単払戻']}")
                else:
                    st.error(f"❌ **【不的中】** 確定着順: {result_data['着順']} （AI予想買い目: {', '.join(raw_buys)}）")
            else:
                st.info("💡 **【レース未確定】** レース終了後に再度ボタンを押すと、公式の確定着順と払戻金が自動で読み込まれます。")
