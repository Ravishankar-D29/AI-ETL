import requests
import json
import sqlite3
import datetime

# --- 1. THE "EXTRACT" PHASE ---
url = "http://localhost:11434/api/generate"
raw_review = "I absolutely loved the battery life on this phone, it lasts two days! However, the screen is way too dim in sunlight and the camera is just okay."

prompt = f"""
Analyze this customer review: "{raw_review}"
Return ONLY a valid JSON object with exactly these two keys:
- "sentiment": a string ("positive", "negative", or "neutral")
- "mentioned_features": a list of strings (e.g., ["battery", "screen"])
Do not include any markdown formatting (like ```json), explanations, or extra text. Just the raw JSON.
"""

payload = {
    "model": "llama3.2",
    "prompt": prompt,
    "stream": False
}

print("🔄 Sending request to local AI... (This may take 5-15 seconds)")
response = requests.post(url, json=payload)

# --- 2. THE "TRANSFORM" PHASE ---
if response.status_code == 200:
    ai_text = response.json()["response"]
    
    print("\n--- 🤖 Raw AI Response ---")
    print(ai_text)
    
    try:
        clean_json_text = ai_text.replace("```json", "").replace("```", "").strip()
        structured_data = json.loads(clean_json_text)
        
        print("\n--- ✅ Successfully Parsed into Structured Data ---")
        print("Type of data:", type(structured_data))
        print("Sentiment:", structured_data["sentiment"])
        print("Features:", structured_data["mentioned_features"])
        
        # --- 3. THE "LOAD" PHASE (Now safely inside the 'try' block!) ---
        db_name = "project1.db"
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customer_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_review TEXT,
                sentiment TEXT,
                mentioned_features TEXT,
                processed_at TIMESTAMP
            )
        """)

        features_string = ", ".join(structured_data["mentioned_features"])
        current_time = datetime.datetime.now()

        cursor.execute("""
            INSERT INTO customer_reviews (original_review, sentiment, mentioned_features, processed_at)
            VALUES (?, ?, ?, ?)
        """, (raw_review, structured_data["sentiment"], features_string, current_time))

        conn.commit()
        print(f"\n✅ Successfully loaded data into {db_name}!")

        cursor.execute("SELECT * FROM customer_reviews")
        rows = cursor.fetchall()

        print("\n--- 🗄️ Current Data in Database ---")
        for row in rows:
            print(f"ID: {row[0]} | Sentiment: {row[2]} | Features: {row[3]}")

        conn.close()
        
    except json.JSONDecodeError:
        print("\n⚠️ Warning: The AI did not return perfect JSON. Check the raw response above.")
else:
    print(f"❌ Error: Failed to connect to Ollama. Status code: {response.status_code}")