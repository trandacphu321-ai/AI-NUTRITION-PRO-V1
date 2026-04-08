import pandas as pd
import os

def train_and_prepare_dataset():
    if not os.path.exists('food.csv'):
        print("❌ Không tìm thấy food.csv")
        return

    df = pd.read_csv('food.csv')
    
    # 1. Làm sạch và đổi tên các cột chính
    df = df.rename(columns={'Description': 'name', 'Category': 'category'})
    
    # 2. Chuyển đổi dữ liệu số và tính Calories
    nutrients = ['Data.Protein', 'Data.Carbohydrate', 'Data.Fat.Total Lipid', 'Data.Fiber']
    for col in nutrients:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

    # Công thức: Protein*4 + Carbs*4 + Fat*9
    df['calories'] = (df['Data.Protein'] * 4) + (df['Data.Carbohydrate'] * 4) + (df['Data.Fat.Total Lipid'] * 9)

    # 3. Phân loại mục tiêu dựa trên BMI (như đã làm ở bước trước)
    def classify(row):
        if row['calories'] < 150: return 'GiamCan'
        elif row['calories'] > 300: return 'TangCan'
        return 'GiuDang'
    
    df['diet_type'] = df.apply(classify, axis=1)

    # 4. Lưu lại dataset đã xử lý
    df.to_csv('food_trained.csv', index=False)
    print("✅ Đã tạo xong Dataset mới với đầy đủ các chỉ số Kcal, Đạm, Béo, Xơ.")

if __name__ == "__main__":
    train_and_prepare_dataset()