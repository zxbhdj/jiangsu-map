import streamlit as st
import folium
from streamlit_folium import st_folium
import json
import os

# --- 1. 基础配置与数据加载 ---
st.set_page_config(layout="wide", page_title="江苏旅游交互系统")

DATA_FILE = "tourist_data_v2.json"
ADMIN_PASSWORD = "666"  # 你可以修改你的管理员密码

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

if 'db' not in st.session_state:
    st.session_state.db = load_data()

# --- 2. 侧边栏：身份切换与模式识别 ---
st.sidebar.title("🏮 系统导航")
role = st.sidebar.radio("选择访问模式", ["用户模式 (User)", "管理员模式 (Admin)"])

is_admin = False
if role == "管理员模式 (Admin)":
    pwd = st.sidebar.text_input("请输入管理员密码", type="password")
    if pwd == ADMIN_PASSWORD:
        is_admin = True
        st.sidebar.success("验证通过：管理员权限已开启")
    elif pwd != "":
        st.sidebar.error("密码错误")

st.sidebar.markdown("---")

# --- 3. 逻辑分流：用户查询 vs 管理员编辑 ---
filtered_db = st.session_state.db # 默认显示全部

if not is_admin:
    # --- 用户模式查询面板 ---
    st.sidebar.subheader("🔍 景点筛选")
    
    # 获取所有已存在的种类
    all_categories = set()
    for city in st.session_state.db.values():
        for spot in city.get("spots", []):
            all_categories.add(spot.get("category", "其他"))
    
    sel_categories = st.sidebar.multiselect("选择你感兴趣的种类", list(all_categories), default=list(all_categories))
    min_hot = st.sidebar.slider("最低热度要求 (⭐)", 1, 5, 1)

    # 执行过滤逻辑（仅用于地图显示，不改变原始数据库）
    temp_db = {}
    for city, data in st.session_state.db.items():
        matched_spots = []
        for s in data.get("spots", []):
            hot_count = len(s.get("hot", "")) 
            if s.get("category") in sel_categories and hot_count >= min_hot:
                matched_spots.append(s)
        if matched_spots:
            temp_db[city] = {"spots": matched_spots}
    filtered_db = temp_db

else:
    # --- 管理员模式编辑面板 ---
    st.sidebar.subheader("⚙️ 景点数据管理")
    cities = ["南京市", "苏州市", "无锡市", "徐州市", "常州市", "南通市", "连云港市", "淮安市", "盐城市", "扬州市", "镇江市", "泰州市", "宿迁市"]
    
    admin_action = st.sidebar.selectbox("操作类型", ["新增/修改景点", "删除景点"])
    
    if admin_action == "新增/修改景点":
        with st.sidebar.form("admin_form"):
            city = st.selectbox("所属城市", cities)
            name = st.text_input("景点名称")
            lat = st.number_input("经度 (Lat)", value=32.0, format="%.4f")
            lng = st.number_input("纬度 (Lng)", value=118.0, format="%.4f")
            category = st.selectbox("种类", ["自然风光", "历史遗迹", "主题乐园", "现代都市", "美食街", "文化场馆","餐饮店","文创店","宾馆","便利店","土特产店"])
            hot_num = st.slider("热度指数", 1, 5, 3)
            hours = st.text_input("营业时间", "09:00 - 17:00")
            price = st.text_input("门票价格", "免费")
            desc = st.text_area("简介")
            
            if st.form_submit_button("提交更改"):
                if name:
                    if city not in st.session_state.db: st.session_state.db[city] = {"spots": []}
                    spots = st.session_state.db[city]["spots"]
                    st.session_state.db[city]["spots"] = [s for s in spots if s['name'] != name]
                    st.session_state.db[city]["spots"].append({
                        "name": name, "pos": [lat, lng], "category": category,
                        "hot": "⭐" * hot_num, "hours": hours, "price": price, "desc": desc
                    })
                    save_data(st.session_state.db)
                    st.rerun()

    elif admin_action == "删除景点":
        del_city = st.sidebar.selectbox("选择城市", list(st.session_state.db.keys()))
        if del_city:
            spot_names = [s['name'] for s in st.session_state.db[del_city]["spots"]]
            target = st.sidebar.selectbox("选择要删除的景点", spot_names)
            if st.sidebar.button("确认删除"):
                st.session_state.db[del_city]["spots"] = [s for s in st.session_state.db[del_city]["spots"] if s['name'] != target]
                save_data(st.session_state.db)
                st.rerun()

# --- 4. 地图展示区域 ---
st.title("🗺️ 江苏省智慧旅游交互地图")
if not is_admin:
    st.info("💡 提示：您当前处于**用户模式**，可以在左侧按喜好筛选景点。管理员请切换模式并输入密码。")

# 初始化 Folium 地图
m = folium.Map(location=[32.5, 119.9], zoom_start=7, tiles="CartoDB positron")

# 加载边界
if os.path.exists('jiangsu_boundaries.geojson'):
    with open('jiangsu_boundaries.geojson', 'r', encoding='utf-8') as f:
        folium.GeoJson(json.load(f), style_function=lambda x: {'fillColor': '#3186cc', 'color': 'black', 'weight': 1, 'fillOpacity': 0.1}).add_to(m)

# 渲染过滤后的景点
for city_name, data in filtered_db.items():
    for spot in data.get("spots", []):
        popup_content = f"""
        <div style="width:200px">
            <h4 style="margin-bottom:2px">{spot['name']}</h4>
            <small style="color:orange">{spot.get('category','')}</small>
            <p style="font-size:12px; margin:5px 0;">热度：{spot.get('hot','')}<br>
            门票：{spot.get('price','')}<br>
            时间：{spot.get('hours','')}</p>
            <p style="font-size:11px; color:#666">{spot.get('desc','')}</p>
        </div>
        """
        folium.Marker(
            location=spot["pos"],
            popup=folium.Popup(popup_content, max_width=300),
            tooltip=f"{spot['name']} ({spot.get('category','')})",
            icon=folium.Icon(color="blue" if not is_admin else "red", icon="info-sign")
        ).add_to(m)

st_folium(m, width=1100, height=600)
