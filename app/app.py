# Importing essential libraries and modules
from flask import Flask, render_template, request, jsonify, redirect
from markupsafe import Markup
import numpy as np
import pandas as pd
from utils.disease import disease_dic
from utils.fertilizer import fertilizer_dic
import requests
import config
import pickle
import io
import torch
from torchvision import transforms
from PIL import Image
from utils.model import ResNet9
from googletrans import Translator


# ================================== LOAD MODELS ===============================================

# Disease classes
disease_classes = [
    'Apple___Apple_scab', 'Apple___Black_rot', 'Apple___Cedar_apple_rust', 'Apple___healthy',
    'Blueberry___healthy', 'Cherry_(including_sour)___Powdery_mildew',
    'Cherry_(including_sour)___healthy', 'Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot',
    'Corn_(maize)___Common_rust_', 'Corn_(maize)___Northern_Leaf_Blight', 'Corn_(maize)___healthy',
    'Grape___Black_rot', 'Grape___Esca_(Black_Measles)', 'Grape___Leaf_blight_(Isariopsis_Leaf_Spot)',
    'Grape___healthy', 'Orange___Haunglongbing_(Citrus_greening)', 'Peach___Bacterial_spot',
    'Peach___healthy', 'Pepper,_bell___Bacterial_spot', 'Pepper,_bell___healthy',
    'Potato___Early_blight', 'Potato___Late_blight', 'Potato___healthy', 'Raspberry___healthy',
    'Soybean___healthy', 'Squash___Powdery_mildew', 'Strawberry___Leaf_scorch', 'Strawberry___healthy',
    'Tomato___Bacterial_spot', 'Tomato___Early_blight', 'Tomato___Late_blight', 'Tomato___Leaf_Mold',
    'Tomato___Septoria_leaf_spot', 'Tomato___Spider_mites Two-spotted_spider_mite', 'Tomato___Target_Spot',
    'Tomato___Tomato_Yellow_Leaf_Curl_Virus', 'Tomato___Tomato_mosaic_virus', 'Tomato___healthy'
]

# Load disease model
disease_model_path = 'models/plant_disease_model.pth'
disease_model = ResNet9(3, len(disease_classes))
disease_model.load_state_dict(torch.load(disease_model_path, map_location=torch.device('cpu')))
disease_model.eval()

# Load crop recommendation model
crop_recommendation_model_path = 'models/RandomForest.pkl'
crop_recommendation_model = pickle.load(open(crop_recommendation_model_path, 'rb'))

# Translator
translator = Translator()

# ================================ CUSTOM FUNCTIONS ============================================

def weather_fetch(city_name):
    api_key = config.weather_api_key
    base_url = "http://api.openweathermap.org/data/2.5/weather?"
    complete_url = base_url + f"appid={api_key}&q={city_name}"
    response = requests.get(complete_url)
    x = response.json()
    if x["cod"] != "404":
        y = x["main"]
        temperature = round((y["temp"] - 273.15), 2)
        humidity = y["humidity"]
        return temperature, humidity
    return None

def predict_image(img, model=disease_model):
    transform = transforms.Compose([
        transforms.Resize(256),
        transforms.ToTensor(),
    ])
    image = Image.open(io.BytesIO(img))
    img_t = transform(image)
    img_u = torch.unsqueeze(img_t, 0)
    yb = model(img_u)
    _, preds = torch.max(yb, dim=1)
    prediction = disease_classes[preds[0].item()]
    return prediction

# ================================ FLASK APP ================================================

app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html', title='Harvestify - Home')

@app.route('/crop-recommend')
def crop_recommend():
    return render_template('crop.html', title='Harvestify - Crop Recommendation')

@app.route('/fertilizer')
def fertilizer_recommendation():
    return render_template('fertilizer.html', title='Harvestify - Fertilizer Suggestion')

@app.route('/market-prices')
def market_prices():
    try:
        response = requests.get("https://api.example.com/market-prices")
        data = response.json()
    except:
        data = {"Tomato": {"price": "₹25/kg", "market": "Bangalore"}}
    return jsonify(data)

@app.route('/subsidies')
def subsidies():
    try:
        response = requests.get("https://api.example.com/agri-schemes")
        all_schemes = response.json()
        data = {scheme['crop']: scheme['details'] for scheme in all_schemes if scheme['crop'] in ['Tomato','Potato']}
    except:
        data = {"Tomato": ["Fertilizer subsidy: Scheme X"]}
    return jsonify(data)

@app.route('/translate/<lang>/<text>')
def translate_text(lang, text):
    if lang.lower() in ['kn', 'mr']:
        dest_lang = 'kn' if lang.lower() == 'kn' else 'mr'
        translated = translator.translate(text, src='en', dest=dest_lang).text
        return jsonify({"translated": translated})
    return jsonify({"translated": text})

# ===================== CROP PREDICTION =====================

@app.route('/crop-predict', methods=['POST'])
def crop_prediction():
    N = int(request.form['nitrogen'])
    P = int(request.form['phosphorous'])
    K = int(request.form['pottasium'])
    ph = float(request.form['ph'])
    rainfall = float(request.form['rainfall'])
    city = request.form.get("city")
    weather = weather_fetch(city)
    if weather:
        temperature, humidity = weather
        data = np.array([[N, P, K, temperature, humidity, ph, rainfall]])
        final_prediction = crop_recommendation_model.predict(data)[0]
        return render_template('crop-result.html', prediction=final_prediction, title='Harvestify - Crop Recommendation')
    else:
        return render_template('try_again.html', title='Harvestify - Crop Recommendation')

# ===================== FERTILIZER PREDICTION =====================
@app.route('/fertilizer-predict', methods=['POST'])
def fert_recommend():
    crop_name = str(request.form['cropname'])
    N = int(request.form['nitrogen'])
    P = int(request.form['phosphorous'])
    K = int(request.form['pottasium'])
    df = pd.read_csv('Data/fertilizer.csv')
    if crop_name not in df['Crop'].values:
        response = "Crop data not found."
        return render_template('fertilizer-result.html', recommendation=response, title='Harvestify - Fertilizer Suggestion')
    nr = df[df['Crop'] == crop_name]['N'].iloc[0]
    pr = df[df['Crop'] == crop_name]['P'].iloc[0]
    kr = df[df['Crop'] == crop_name]['K'].iloc[0]
    n = nr - N
    p = pr - P
    k = kr - K
    temp = {abs(n): "N", abs(p): "P", abs(k): "K"}
    max_value = temp[max(temp.keys())]
    if max_value == "N":
        key = 'NHigh' if n < 0 else 'Nlow'
    elif max_value == "P":
        key = 'PHigh' if p < 0 else 'Plow'
    else:
        key = 'KHigh' if k < 0 else 'Klow'
    response = Markup(str(fertilizer_dic[key]))
    return render_template('fertilizer-result.html', recommendation=response, title='Harvestify - Fertilizer Suggestion')

# ===================== DISEASE PREDICTION =====================
@app.route('/disease-predict', methods=['GET', 'POST'])
def disease_prediction():
    if request.method == 'POST':
        if 'file' not in request.files:
            return redirect(request.url)
        file = request.files.get('file')
        if not file:
            return render_template('disease.html', title='Harvestify - Disease Detection')
        try:
            img = file.read()
            prediction = predict_image(img)
            prediction = Markup(str(disease_dic[prediction]))
            return render_template('disease-result.html', prediction=prediction, title='Harvestify - Disease Detection')
        except:
            return render_template('disease.html', title='Harvestify - Disease Detection')
    return render_template('disease.html', title='Harvestify - Disease Detection')

# ================================ RUN APP ================================================

if __name__ == '__main__':
    app.run(debug=False)