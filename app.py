import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="每日飲食熱量分析器", page_icon="🍱", layout="wide")

# 每份的概略值：熱量(kcal)、蛋白質(g)、脂肪(g)、碳水(g)
FOODS = {
    "白飯 1碗": (280, 5, 0.5, 62),
    "水煮蛋 1顆": (75, 7, 5, 1),
    "雞胸肉 100g": (120, 23, 2, 0),
    "滷雞腿 1支": (300, 28, 18, 5),
    "炒青菜 1份": (90, 2, 6, 7),
    "無糖豆漿 400ml": (140, 14, 7, 6),
    "全脂鮮奶 240ml": (155, 8, 9, 12),
    "吐司 1片": (130, 4, 2, 24),
    "蛋餅 1份": (270, 9, 12, 31),
    "地瓜 150g": (180, 2, 0.3, 42),
    "香蕉 1根": (100, 1, 0.3, 26),
    "蘋果 1顆": (100, 0.5, 0.3, 25),
    "牛肉麵 1碗": (650, 30, 22, 80),
    "排骨便當 1個": (800, 30, 32, 95),
    "珍珠奶茶 700ml": (600, 5, 18, 105),
}
MEALS = ["早餐", "午餐", "晚餐", "點心"]
NUMS = ["熱量", "蛋白質", "脂肪", "碳水"]
COLS = ["餐別", "食物", "份數"] + NUMS
ACTIVITY = {"久坐": 1.2, "輕度活動（每週1–3天）": 1.375,
            "中度活動（每週3–5天）": 1.55, "高度活動（每週6–7天）": 1.725}

if "records" not in st.session_state:
    st.session_state.records = []


def add(meal, name, qty, values):
    row = {"餐別": meal, "食物": name, "份數": qty}
    row.update({k: round(v * qty, 1) for k, v in zip(NUMS, values)})
    st.session_state.records.append(row)


st.title("每日飲食熱量分析器")
st.caption("記錄一天的飲食，查看熱量與三大營養素。數值為概略估計，不是醫療或營養建議。")

with st.sidebar:
    st.header("個人資料（限成人）")
    sex = st.radio("生理性別", ["男", "女"], horizontal=True)
    age = st.number_input("年齡", 18, 100, 20)
    height = st.number_input("身高（cm）", 120.0, 220.0, 170.0)
    weight = st.number_input("體重（kg）", 30.0, 250.0, 65.0)
    activity = st.selectbox("活動量", list(ACTIVITY))

# Mifflin-St Jeor 公式
bmr = 10 * weight + 6.25 * height - 5 * age + (5 if sex == "男" else -161)
tdee = bmr * ACTIVITY[activity]

t1, t2, t3 = st.tabs(["從清單新增", "自行輸入", "上傳 CSV"])
with t1:
    with st.form("pick", clear_on_submit=True):
        meal = st.selectbox("餐別", MEALS)
        food = st.selectbox("食物", list(FOODS))
        qty = st.number_input("份數", 0.5, 20.0, 1.0, 0.5)
        if st.form_submit_button("新增紀錄"):
            add(meal, food, qty, FOODS[food])
with t2:
    with st.form("custom", clear_on_submit=True):
        meal2 = st.selectbox("餐別", MEALS)
        name = st.text_input("食物名稱")
        values = [st.number_input(f"每份{k}（{'kcal' if k == '熱量' else 'g'}）", 0.0, 5000.0, 0.0) for k in NUMS]
        qty2 = st.number_input("份數", 0.5, 20.0, 1.0, 0.5)
        if st.form_submit_button("新增紀錄"):
            if name.strip():
                add(meal2, name.strip(), qty2, values)
            else:
                st.error("請輸入食物名稱。")
with t3:
    st.write("欄位：" + "、".join(COLS) + "。營養數值請填該列的總量。可直接上傳本系統下載的檔案。")
    file = st.file_uploader("選擇 UTF-8 編碼的 CSV", type="csv")
    if file and st.button("匯入資料"):
        try:
            data = pd.read_csv(file, encoding="utf-8-sig")[COLS]
            data[["份數"] + NUMS] = data[["份數"] + NUMS].apply(pd.to_numeric)
            if data.isna().any().any() or (data[["份數"] + NUMS] < 0).any().any():
                raise ValueError("有空白或負數")
            if not data["餐別"].isin(MEALS).all():
                raise ValueError("餐別只能是早餐、午餐、晚餐、點心")
            st.session_state.records += data.to_dict("records")
            st.success(f"已匯入 {len(data)} 筆。")
        except Exception as e:
            st.error(f"匯入失敗，請檢查欄位與內容：{e}")

df = pd.DataFrame(st.session_state.records, columns=COLS)
total = df[NUMS].sum()

st.subheader("今日分析")
c1, c2, c3 = st.columns(3)
c1.metric("估計基礎代謝率", f"{bmr:,.0f} kcal")
c2.metric("估計每日消耗", f"{tdee:,.0f} kcal")
c3.metric("今日攝取", f"{total['熱量']:,.0f} kcal")

if df.empty:
    st.info("還沒有紀錄，請從上方新增食物。")
else:
    st.write(f"目前紀錄的攝取量約為估計每日消耗的 {total['熱量'] / tdee:.0%}。")
    left, right = st.columns(2)
    by_meal = df.groupby("餐別")["熱量"].sum().reindex(MEALS, fill_value=0).reset_index()
    left.plotly_chart(px.bar(by_meal, x="餐別", y="熱量", title="各餐熱量（kcal）"))
    macro = pd.DataFrame({"營養素": ["蛋白質", "脂肪", "碳水"],
                          "熱量": [total["蛋白質"] * 4, total["脂肪"] * 9, total["碳水"] * 4]})
    if macro["熱量"].sum() > 0:
        right.plotly_chart(px.pie(macro, names="營養素", values="熱量", title="三大營養素熱量占比"))
    st.dataframe(df, hide_index=True)
    st.download_button("下載飲食紀錄 CSV", df.to_csv(index=False).encode("utf-8-sig"),
                       "飲食紀錄.csv", "text/csv")
    a, b = st.columns(2)
    if a.button("刪除最後一筆"):
        st.session_state.records.pop()
        st.rerun()
    if b.button("清除全部紀錄"):
        st.session_state.records = []
        st.rerun()
