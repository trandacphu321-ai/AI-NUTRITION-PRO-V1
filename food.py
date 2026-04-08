from flask import Flask, request, render_template_string, redirect, url_for
import pandas as pd
import os

# =====================================================================
# 1. TỰ ĐỘNG CHUẨN HÓA DỮ LIỆU MÓN VIỆT NAM (GIỮ NGUYÊN)
# =====================================================================
def prepare_vietnamese_data():
    input_file = 'vietnamese_food.csv'
    output_file = 'food_trained.csv'

    if not os.path.exists(output_file):
        if not os.path.exists(input_file):
            print(f"⚠️ CẢNH BÁO: Không tìm thấy file {input_file}!")
            return pd.DataFrame()

        print("⏳ Đang chuẩn hóa dữ liệu món ăn Việt Nam...")
        df = pd.read_csv(input_file)
        
        # Đổi tên cột
        df = df.rename(columns={
            'Food': 'name',
            'Calories': 'calories',
            'Protein(g)': 'Data.Protein',
            'Carbs(g)': 'Data.Carbohydrate',
            'Fat(g)': 'Data.Fat.Total Lipid',
            'Vitamins': 'Data.Vitamins.Tổng hợp'
        })

        # Phân loại và gắn thẻ ẩn
        def get_category(name):
            name_lower = str(name).lower()
            cat = 'Món Việt'
            if 'phở' in name_lower: cat = 'Phở (Soup)'
            elif 'bún' in name_lower: cat = 'Bún (Soup)'
            elif 'cháo' in name_lower: cat = 'Cháo (Soup)'
            elif 'miến' in name_lower: cat = 'Miến (Soup)'
            elif 'gỏi' in name_lower: cat = 'Gỏi (Vegetable)'
            elif 'cơm' in name_lower: cat = 'Cơm (Rice)'
            elif 'bánh' in name_lower: cat = 'Bánh (Bread)'

            man_keywords = ['bò', 'gà', 'heo', 'lợn', 'cá', 'tôm', 'cua', 'mực', 'chả', 'thịt', 'sườn', 'vịt', 'ốc']
            if any(k in name_lower for k in man_keywords) and 'chay' not in name_lower:
                cat += ' - Meat'
            return cat

        df['category'] = df['name'].apply(get_category)
        df['Data.Fiber'] = 0.0
        df['Data.Sugar Total'] = 0.0

        # Gắn nhãn Calo
        def classify(row):
            if row['calories'] < 350: return 'GiamCan'
            elif row['calories'] > 550: return 'TangCan'
            return 'GiuDang'

        df['diet_type'] = df.apply(classify, axis=1)
        df.to_csv(output_file, index=False)
        print("✅ Đã xử lý xong dữ liệu món Việt!")
        return df
    else:
        return pd.read_csv(output_file)

# Khởi tạo App và Data
app = Flask(__name__)
df = prepare_vietnamese_data()

# =====================================================================
# 2. GIAO DIỆN CHÍNH (GIỮ NGUYÊN TẤT CẢ LABELS ĐÃ SỬA)
# =====================================================================
INDEX_HTML = """
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>AI Nutrition Pro - Thực Đơn Việt</title>
    <style>
        :root { --primary: #10b981; --accent: #f59e0b; --bg: #f3f4f6; --text: #1f2937; --card: #ffffff; --shadow: 0 4px 15px rgba(0,0,0,0.05); }
        body { font-family: 'Inter', system-ui, sans-serif; background: var(--bg); margin: 0; padding: 0; color: var(--text); }
        .wrapper { max-width: 1200px; margin: 0 auto; padding: 40px 20px; }
        header { text-align: center; margin-bottom: 40px; }
        h1 { font-size: 36px; font-weight: 800; color: #111827; margin: 0; letter-spacing: -0.5px; }
        .tagline { font-size: 16px; color: #6b7280; margin-top: 10px; }
        .calculator-card { background: var(--card); padding: 35px; border-radius: 24px; box-shadow: var(--shadow); border-top: 6px solid var(--primary); margin-bottom: 40px; }
        .grid-form { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 25px; }
        .input-group { display: flex; flex-direction: column; gap: 8px; }
        label { font-size: 14px; font-weight: 600; color: #4b5563; }
        input, select { padding: 14px; border: 2px solid #e5e7eb; border-radius: 12px; font-size: 15px; outline: none; transition: 0.2s; background: #fff; }
        input:focus, select:focus { border-color: var(--primary); box-shadow: 0 0 0 3px rgba(16,185,129,0.1); }
        .btn-submit { width: 100%; padding: 16px; background: var(--primary); color: white; border: none; border-radius: 14px; cursor: pointer; font-weight: 700; font-size: 16px; transition: 0.2s; text-transform: uppercase; letter-spacing: 1px; }
        .btn-submit:hover { background: #059669; transform: translateY(-2px); }
        .result-panel { margin-top: 30px; padding: 25px; border-radius: 16px; background: #f0fdf4; border: 1px solid #bbf7d0; display: flex; flex-wrap: wrap; gap: 20px; align-items: center; justify-content: space-between;}
        .stat-box { display: flex; flex-direction: column; }
        .stat-value { font-size: 28px; font-weight: 800; color: #065f46; }
        .stat-label { font-size: 13px; font-weight: 600; color: #059669; text-transform: uppercase; letter-spacing: 0.5px; }
        .ai-advice { flex-basis: 100%; margin-top: 10px; padding-top: 15px; border-top: 1px dashed #a7f3d0; font-style: italic; color: #166534; font-weight: 500; }
        .section-title { font-size: 24px; font-weight: 700; margin: 40px 0 20px 0; display: flex; align-items: center; gap: 10px; }
        .meal-plan-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 25px; margin-bottom: 50px; }
        .meal-card { background: linear-gradient(145deg, #ffffff, #f9fafb); border-radius: 20px; padding: 25px; box-shadow: 0 10px 25px rgba(0,0,0,0.05); border: 1px solid #f3f4f6; position: relative; overflow: hidden; }
        .meal-card::before { content: ''; position: absolute; top: 0; left: 0; width: 6px; height: 100%; }
        .meal-breakfast::before { background: #f59e0b; } .meal-lunch::before { background: #3b82f6; } .meal-dinner::before { background: #8b5cf6; }
        .meal-time { font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 10px; display: flex; align-items: center; gap: 6px; }
        .meal-breakfast .meal-time { color: #f59e0b; } .meal-lunch .meal-time { color: #3b82f6; } .meal-dinner .meal-time { color: #8b5cf6; }
        .meal-name { font-size: 20px; font-weight: 700; color: #111827; margin: 0 0 10px 0; line-height: 1.3; }
        .meal-cal { font-size: 18px; font-weight: 700; color: #4b5563; }
        .food-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 20px; }
        .food-card { background: var(--card); border-radius: 16px; padding: 20px; box-shadow: var(--shadow); border: 1px solid #e5e7eb; transition: 0.2s; display: flex; flex-direction: column; }
        .food-card:hover { transform: translateY(-4px); box-shadow: 0 12px 25px rgba(0,0,0,0.08); border-color: var(--primary); }
        .food-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 10px; }
        .category { font-size: 11px; color: #6b7280; font-weight: 700; text-transform: uppercase; }
        .food-name { font-size: 17px; font-weight: 700; margin: 0 0 10px 0; line-height: 1.3; flex-grow: 1; }
        .macro-row { display: flex; justify-content: space-between; font-size: 13px; color: #4b5563; border-top: 1px solid #f3f4f6; padding-top: 8px; margin-top: 8px; }
        .macro-row b { color: var(--text); }
        .btn-detail { display: block; text-align: center; padding: 10px; background: #f3f4f6; color: #374151; text-decoration: none; border-radius: 10px; margin-top: 15px; font-weight: 600; font-size: 13px; transition: 0.2s; }
        .btn-detail:hover { background: var(--primary); color: white; }
    </style>
</head>
<body>
    <div class="wrapper">
        <header>
            <h1>AI NUTRITION PRO</h1>
            <p class="tagline">Gợi Ý Thực Đơn 3 Bữa & Tính TDEE</p>
        </header>
        
        <div class="calculator-card">
            <form method="get">
                <div class="grid-form">
                    <div class="input-group">
                        <label>Giới tính</label>
                        <select name="gender">
                            <option value="male" {% if req.gender == 'male' %}selected{% endif %}>Nam</option>
                            <option value="female" {% if req.gender == 'female' %}selected{% endif %}>Nữ</option>
                        </select>
                    </div>
                    <div class="input-group">
                        <label>Tuổi (năm)</label>
                        <input type="number" name="age" placeholder="VD: 25" value="{{ req.age }}" required min="10" max="100">
                    </div>
                    <div class="input-group">
                        <label>Cân nặng (kg)</label>
                        <input type="number" name="weight" step="0.1" placeholder="VD: 65" value="{{ req.weight }}" required>
                    </div>
                    <div class="input-group">
                        <label>Chiều cao (cm)</label>
                        <input type="number" name="height" placeholder="VD: 170" value="{{ req.height }}" required>
                    </div>
                    <div class="input-group">
                        <label>Mức độ vận động</label>
                        <select name="activity">
                            <option value="1.2" {% if req.activity == '1.2' %}selected{% endif %}>Ít vận động (Ngồi văn phòng)</option>
                            <option value="1.375" {% if req.activity == '1.375' %}selected{% endif %}>Nhẹ (1-3 ngày/tuần)</option>
                            <option value="1.55" {% if req.activity == '1.55' %}selected{% endif %}>Vừa (3-5 ngày/tuần)</option>
                            <option value="1.725" {% if req.activity == '1.725' %}selected{% endif %}>Nhiều (6-7 ngày/tuần)</option>
                        </select>
                    </div>
                    <div class="input-group">
                        <label>Sở thích ăn uống</label>
                        <select name="diet_pref">
                            <option value="all" {% if req.diet_pref == 'all' %}selected{% endif %}>Ăn uống bình thường</option>
                            <option value="vegetarian" {% if req.diet_pref == 'vegetarian' %}selected{% endif %}>🌿 Ăn Chay</option>
                            <option value="keto" {% if req.diet_pref == 'keto' %}selected{% endif %}>🥑 Low-Carb / Keto</option>
                            <option value="high_protein" {% if req.diet_pref == 'high_protein' %}selected{% endif %}>💪 Giàu Đạm</option>
                        </select>
                    </div>
                </div>
                <button type="submit" class="btn-submit">Tính Toán & Tạo Thực Đơn</button>
            </form>

            {% if result %}
            <div class="result-panel">
                <div class="stat-box">
                    <span class="stat-label">Chỉ số BMI</span>
                    <span class="stat-value">{{ result.bmi }}</span>
                    <span style="font-size: 14px; font-weight: 600; color: #dc2626;">{{ result.status }}</span>
                </div>
                <div class="stat-box">
                    <span class="stat-label">Calo duy trì (TDEE)</span>
                    <span class="stat-value">{{ result.tdee }} <small style="font-size: 16px;">kcal</small></span>
                </div>
                <div class="stat-box">
                    <span class="stat-label">Calo Mục Tiêu AI Khuyên</span>
                    <span class="stat-value" style="color: #ea580c;">{{ result.target_calo }} <small style="font-size: 16px;">kcal/ngày</small></span>
                </div>
                <div class="ai-advice">
                    🤖 Lời khuyên: {{ result.advice }}
                </div>
            </div>
            {% endif %}
        </div>

        {% if meal_plan %}
        <h2 class="section-title">🍽️ Thực Đơn 3 Bữa Đề Xuất Hôm Nay</h2>
        <div class="meal-plan-grid">
            <div class="meal-card meal-breakfast">
                <div class="meal-time">🌅 Bữa Sáng</div>
                <h3 class="meal-name">{{ meal_plan.breakfast.name }}</h3>
                <div class="meal-cal">{{ meal_plan.breakfast.calories | round | int }} kcal</div>
                <div class="macro-row" style="margin-top: 15px; border-top: none;">
                    <span>Protein: {{ meal_plan.breakfast['Data.Protein'] }}g</span>
                    <span>Tinh bột: {{ meal_plan.breakfast['Data.Carbohydrate'] }}g</span>
                    <span>Chất béo: {{ meal_plan.breakfast['Data.Fat.Total Lipid'] }}g</span>
                </div>
                <a href="/detail?id={{ meal_plan.breakfast.original_index }}" class="btn-detail">Xem chi tiết</a>
            </div>

            <div class="meal-card meal-lunch">
                <div class="meal-time">☀️ Bữa Trưa</div>
                <h3 class="meal-name">{{ meal_plan.lunch.name }}</h3>
                <div class="meal-cal">{{ meal_plan.lunch.calories | round | int }} kcal</div>
                <div class="macro-row" style="margin-top: 15px; border-top: none;">
                    <span>Protein: {{ meal_plan.lunch['Data.Protein'] }}g</span>
                    <span>Tinh bột: {{ meal_plan.lunch['Data.Carbohydrate'] }}g</span>
                    <span>Chất béo: {{ meal_plan.lunch['Data.Fat.Total Lipid'] }}g</span>
                </div>
                <a href="/detail?id={{ meal_plan.lunch.original_index }}" class="btn-detail">Xem chi tiết</a>
            </div>

            <div class="meal-card meal-dinner">
                <div class="meal-time">🌙 Bữa Tối</div>
                <h3 class="meal-name">{{ meal_plan.dinner.name }}</h3>
                <div class="meal-cal">{{ meal_plan.dinner.calories | round | int }} kcal</div>
                <div class="macro-row" style="margin-top: 15px; border-top: none;">
                    <span>Protein: {{ meal_plan.dinner['Data.Protein'] }}g</span>
                    <span>Tinh bột: {{ meal_plan.dinner['Data.Carbohydrate'] }}g</span>
                    <span>Chất béo: {{ meal_plan.dinner['Data.Fat.Total Lipid'] }}g</span>
                </div>
                <a href="/detail?id={{ meal_plan.dinner.original_index }}" class="btn-detail">Xem chi tiết</a>
            </div>
        </div>
        {% endif %}

        {% if items %}
        <h2 class="section-title">✨ Các Lựa Chọn Khác Từ Ẩm Thực Việt</h2>
        <div class="food-grid">
            {% for row in items %}
            <div class="food-card">
                <div class="food-header">
                    <span class="category">{{ row.category }}</span>
                    <span style="font-weight:bold; color: #f59e0b;">{{ row.calories | round | int }} kcal</span>
                </div>
                <h3 class="food-name">{{ row.name }}</h3>
                
                <div class="macro-row">
                    <span>Calo: <b>{{ row.calories | round | int }}</b></span>
                    <span>Protein: <b>{{ row['Data.Protein'] }}g</b></span>
                </div>
                <div class="macro-row" style="border:none; padding:0; margin-top:4px;">
                    <span>Tinh bột: <b>{{ row['Data.Carbohydrate'] }}g</b></span>
                    <span>Chất béo: <b>{{ row['Data.Fat.Total Lipid'] }}g</b></span>
                </div>
                
                <a href="/detail?id={{ row.original_index }}" class="btn-detail">Xem chi tiết ➔</a>
            </div>
            {% endfor %}
        </div>
        {% endif %}
    </div>
</body>
</html>
"""

# =====================================================================
# 3. GIAO DIỆN CHI TIẾT (ĐÃ SỬA LỖI LỆCH HÀNG TỔNG HỢP)
# =====================================================================
DETAIL_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Chi tiết dinh dưỡng</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root { --primary: #10b981; --primary-light: #ecfdf5; --primary-dark: #059669; --bg: #f9fafb; --card: #ffffff; --text: #111827; --border: #e5e7eb; }
        body { font-family: 'Inter', sans-serif; background: var(--bg); padding: 40px 20px; color: var(--text); }
        .detail-wrapper { max-width: 900px; margin: 0 auto; }
        .back-link { display: inline-block; margin-bottom: 20px; text-decoration: none; color: #4b5563; font-weight: 600; padding: 10px 20px; background: white; border-radius: 12px; border: 1px solid var(--border); transition: 0.2s; }
        .back-link:hover { background: #f9fafb; color: #111827; }
        .content-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 30px; }
        .box { background: var(--card); padding: 30px; border-radius: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.05); }
        
        @media (max-width: 768px) { .content-grid { grid-template-columns: 1fr; } }
        
        h1 { margin: 0 0 5px 0; font-size: 24px; }
        .category { font-size: 13px; color: #6b7280; text-transform: uppercase; font-weight: 700; }
        
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 15px; border-bottom: 1px solid var(--border); text-align: left; }
        th { background: #f8fafc; font-size: 13px; color: #6b7280; text-transform: uppercase; }
        
        /* CĂN CHỈNH LẠI CỘT ĐỊNH LƯỢNG CHO THẲNG HÀNG BÊN PHẢI */
        td:last-child { 
            text-align: right; 
        }
        
        .value-badge { 
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: var(--primary-light); 
            color: var(--primary-dark); 
            padding: 8px 16px; /* Tăng padding sang 2 bên */
            border-radius: 12px; 
            font-weight: 700; 
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 15px;
            min-width: 100px; /* Độ rộng tối thiểu để các con số bằng nhau */
            width: fit-content; /* Tự mở rộng cho dòng chữ dài nhưng vẫn giữ lề phải */
            white-space: nowrap; /* Không cho chữ xuống dòng trong badge */
            border: 1px solid rgba(16, 185, 129, 0.2);
        }

        .chart-container { position: relative; height: 300px; width: 100%; display: flex; justify-content: center; align-items: center; margin-top: 20px;}
    </style>
</head>
<body>
    <div class="detail-wrapper">
        <a href="javascript:history.back()" class="back-link">← Quay lại danh sách</a>
        
        <div class="content-grid">
            <div class="box">
                <span class="category">{{ item.category }}</span>
                <h1>{{ item.name }}</h1>
                
                <table>
                    <thead>
                        <tr><th>Thành phần (100g)</th><th>Định lượng</th></tr>
                    </thead>
                    <tbody>
                        {% for key, value in item.items() %}
                        {% if key == 'calories' or key == 'Data.Protein' or key == 'Data.Carbohydrate' or key == 'Data.Fat.Total Lipid' or 'Data.Vitamins' in key %}
                        <tr>
                            <td>
                                {% if key == 'calories' %} Năng lượng (Kcal)
                                {% elif key == 'Data.Protein' %} Chất đạm (Protein)
                                {% elif key == 'Data.Carbohydrate' %} Tinh bột (Carb)
                                {% elif key == 'Data.Fat.Total Lipid' %} Chất béo (Fat)
                                {% else %} {{ key.replace('Data.Vitamins.', '') }}
                                {% endif %}
                            </td>
                            <td>
                                <span class="value-badge">
                                    {% if value is number %}{{ "%.2f"|format(value) }}{% else %}{{ value }}{% endif %}
                                </span>
                            </td>
                        </tr>
                        {% endif %}
                        {% endfor %}
                    </tbody>
                </table>
            </div>

            <div class="box">
                <h3 style="margin:0 0 10px 0; text-align:center;">Phân Bổ Dinh Dưỡng (Macro)</h3>
                <p style="text-align:center; font-size:13px; color:#6b7280; margin:0;">Tỉ lệ phần trăm các chất sinh năng lượng</p>
                <div class="chart-container">
                    <canvas id="macroChart"></canvas>
                </div>
            </div>
        </div>
    </div>

    <script>
        const ctx = document.getElementById('macroChart').getContext('2d');
        const proteinCal = Number('{{ item.get("Data.Protein", 0) }}') * 4;
        const carbCal = Number('{{ item.get("Data.Carbohydrate", 0) }}') * 4;
        const fatCal = Number('{{ item.get("Data.Fat.Total Lipid", 0) }}') * 9;

        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Đạm (Protein)', 'Tinh bột (Carb)', 'Chất béo (Fat)'],
                datasets: [{
                    data: [proteinCal, carbCal, fatCal],
                    backgroundColor: ['#3b82f6', '#10b981', '#f59e0b'],
                    borderWidth: 0,
                    hoverOffset: 10
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'bottom', labels: { padding: 20, font: {family: 'Inter'} } }
                },
                cutout: '65%'
            }
        });
    </script>
</body>
</html>
"""

# =====================================================================
# 4. ROUTE VÀ LOGIC XỬ LÝ (GIỮ NGUYÊN)
# =====================================================================
@app.route('/')
def index():
    req = {
        'age': request.args.get('age', ''),
        'weight': request.args.get('weight', ''),
        'height': request.args.get('height', ''),
        'gender': request.args.get('gender', 'male'),
        'activity': request.args.get('activity', '1.2'),
        'diet_pref': request.args.get('diet_pref', 'all')
    }
    
    result, meal_plan = None, None
    items = []

    if req['weight'] and req['height'] and req['age']:
        try:
            w = float(req['weight']); h = float(req['height']); age = int(req['age']); activity = float(req['activity'])
            h_m = h / 100; bmi = round(w / (h_m * h_m), 1)
            bmr = (10 * w) + (6.25 * h) - (5 * age) + (5 if req['gender'] == 'male' else -161)
            tdee = round(bmr * activity)
            
            if bmi < 18.5: status, diet_target, target_calo = "Gầy", "TangCan", tdee + 500; advice = f"Bạn cần dư thừa năng lượng để tăng cân. Cố gắng ăn {target_calo} kcal/ngày."
            elif 18.5 <= bmi < 24.9: status, diet_target, target_calo = "Bình thường", "GiuDang", tdee; advice = f"Tuyệt vời! Bạn chỉ cần duy trì ăn đúng {target_calo} kcal để giữ dáng."
            else: status, diet_target, target_calo = "Thừa cân/Béo phì", "GiamCan", tdee - 500; advice = f"Bạn nên tạo thâm hụt calo để giảm cân. Hãy ăn khoảng {target_calo} kcal/ngày."

            result = {'bmi': bmi, 'status': status, 'tdee': tdee, 'target_calo': target_calo, 'advice': advice}

            temp_df = df.copy(); temp_df['original_index'] = temp_df.index
            if req['diet_pref'] == 'vegetarian': temp_df = temp_df[~temp_df['category'].str.lower().str.contains('meat|bò|gà|heo|lợn|cá|tôm', na=False)]
            elif req['diet_pref'] == 'keto': temp_df = temp_df[temp_df['Data.Carbohydrate'] < 30]
            elif req['diet_pref'] == 'high_protein': temp_df = temp_df[temp_df['Data.Protein'] > 15]

            filtered = temp_df[temp_df['diet_type'] == diet_target]
            if filtered.empty: filtered = temp_df

            if not filtered.empty:
                b_mask = filtered['category'].str.lower().str.contains('bread|bánh|miến|phở|bún', na=False)
                b_pool = filtered[b_mask] if not filtered[b_mask].empty else filtered
                breakfast = b_pool.sample(1).to_dict('records')[0]
                m_mask = filtered['category'].str.lower().str.contains('rice|soup|meat|cơm|cháo|gỏi', na=False)
                m_pool = filtered[m_mask] if not filtered[m_mask].empty else filtered
                lunch_dinner = m_pool.sample(min(2, len(m_pool))).to_dict('records')
                lunch = lunch_dinner[0]; dinner = lunch_dinner[1] if len(lunch_dinner) > 1 else lunch
                meal_plan = {'breakfast': breakfast, 'lunch': lunch, 'dinner': dinner}
                used_idx = [breakfast['original_index'], lunch['original_index'], dinner['original_index']]
                items = filtered[~filtered['original_index'].isin(used_idx)].sample(min(12, len(filtered)-3)).to_dict('records')
        except Exception as e: print("Lỗi:", e)

    return render_template_string(INDEX_HTML, req=req, result=result, meal_plan=meal_plan, items=items)

@app.route('/detail')
def detail():
    idx = request.args.get('id', type=int)
    if idx is None or df.empty or idx < 0 or idx >= len(df): return redirect(url_for('index'))
    item = df.iloc[idx].to_dict()
    return render_template_string(DETAIL_HTML, item=item)

if __name__ == '__main__':
    app.run(debug=True, port=5000)