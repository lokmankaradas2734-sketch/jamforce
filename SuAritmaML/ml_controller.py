
import numpy as np
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestRegressor
import random

class MLController:
    def __init__(self):
        # 1. Pompa Kontrol Modeli (Mevcut)
        self.pump_model = DecisionTreeClassifier()
        self.is_pump_trained = False
        
        # 2. Kalite/Verimlilik Modeli (Yeni)
        # Girdi: [Bulanıklık, pH]
        # Çıktı: [Verimlilik Skoru (0-100)]
        self.quality_model = RandomForestRegressor(n_estimators=10)
        self.is_quality_trained = False

    def generate_pump_training_data(self, n_samples=1000):
        # ... (Eski kod aynen kalıyor, sadece isim netleşti)
        X = []
        y = []
        for _ in range(n_samples):
            level = random.uniform(0, 100)
            motor_status = random.choice([0, 1])
            action = 0
            if level <= 60: action = 1
            elif level >= 100: action = 0
            else: action = motor_status
            X.append([level, motor_status])
            y.append(action)
        return np.array(X), np.array(y)

    def generate_quality_training_data(self, n_samples=1000):
        """
        Su kalitesine göre verimlilik skoru üreten eğitim verisi.
        """
        X = [] # [Turbidity, pH]
        y = [] # Efficiency Score
        
        for _ in range(n_samples):
            turbidity = random.uniform(0, 100) # 0: Temiz, 100: Çok Kirli
            ph = random.uniform(0, 14) # 7: Nötr
            
            # Kural tabanlı veri üretimi (Modelin öğrenmesi için)
            # İdeal: Turbidity düşük, pH 6.5-8.5 arası
            
            score = 100
            
            # Bulanıklık cezası
            score -= turbidity * 0.8 # Bulanıklık arttıkça skor düşer
            
            # pH cezası (7'den uzaklaştıkça düşer)
            ph_diff = abs(ph - 7.0)
            if ph_diff > 1.5:
                score -= (ph_diff - 1.5) * 10
                
            score = max(0, min(100, score)) # 0-100 arasına sıkıştır
            
            X.append([turbidity, ph])
            y.append(score)
            
        return np.array(X), np.array(y)

    def train(self):
        print("ML Modelleri eğitiliyor...")
        
        # Pompa Modelini Eğit
        X_pump, y_pump = self.generate_pump_training_data()
        self.pump_model.fit(X_pump, y_pump)
        self.is_pump_trained = True
        
        # Kalite Modelini Eğit
        X_qual, y_qual = self.generate_quality_training_data()
        self.quality_model.fit(X_qual, y_qual)
        self.is_quality_trained = True
        
        print("Modeller hazır.")

    def predict_pump_action(self, level_percentage, current_motor_status):
        if not self.is_pump_trained: return 0
        return self.pump_model.predict([[level_percentage, current_motor_status]])[0]

    def predict_efficiency(self, turbidity, ph):
        """
        Verilen su değerleri için verimlilik tahmini yapar.
        """
        if not self.is_quality_trained: return 50.0 # Varsayılan
        prediction = self.quality_model.predict([[turbidity, ph]])
        return prediction[0]

    def is_water_potable(self, turbidity, ph):
        """
        Suyun içilebilir olup olmadığını kontrol eder.
        Kriterler: Bulanıklık < 5 NTU ve pH 6.5 - 8.5 arası.
        """
        if turbidity < 5 and 6.5 <= ph <= 8.5:
            return True
        return False

    def is_treatable(self, turbidity, ph):
        """
        Suyun arıtıma uygun olup olmadığına karar verir.
        
        DONANIM KISITLAMALARI (UV-C ve REÇİNE):
        1. UV-C Işığı: Bulanıklık yüksekse (tortu varsa) ışık bakteriye ulaşamaz.
           Limit: < 50 NTU
           
        2. İyon Değiştirici Reçine: Aşırı asidik veya bazik su reçine boncuklarını bozar/eritir.
           Limit: 5.5 < pH < 8.5
        """
        
        # 1. Reçine Koruması (pH Kontrolü)
        if ph < 5.5 or ph > 8.5:
            return False, f"HASSAS REÇİNE RİSKİ (pH {ph:.1f})"
            
        # 2. UV-C Penetrasyon Kontrolü (Bulanıklık)
        if turbidity > 50:
            return False, f"UV IŞIĞI GEÇEMEZ (Bulanıklık {turbidity:.1f})"
            
        return True, "ARITILABİLİR (UV ve Reçine Uygun)"


