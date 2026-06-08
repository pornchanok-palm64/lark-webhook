from flask import Flask, request, jsonify
import requests
from bs4 import BeautifulSoup
import urllib3
urllib3.disable_warnings()

app = Flask(__name__)

# ====== CONFIG ======
BASE_URL = "https://service.co.th/thesummercoffee"
COOKIE = (
    "_identity-app_thesummercoffee=cb5b521be744520cc6b9e1227aa21f93489c68721b18d3fe6b1dae1"
    "21776f5b4a%3A2%3A%7Bi%3A0%3Bs%3A29%3A%22_identity-app_thesummercoffee%22%3Bi%3A1%3Bs%3A48%3A"
    "%22%5B105%2C%22_nFzeKql0soMcEzpL-oLUlBgej_gcau1%22%2C2592000%5D%22%3B%7D; "
    "_csrf-app_thesummercoffee=94503d22aca5030c9b9d828be41da395f26e34500ef935381c8de835a1a0002ba"
    "%3A2%3A%7Bi%3A0%3Bs%3A25%3A%22_csrf-app_thesummercoffee%22%3Bi%3A1%3Bs%3A32%3A"
    "%223y5r1a4-SZd8ZQ_YPczfF4Iva0pC2L9z%22%3B%7D; "
    "service-app_thesummercoffee=kv6oro926f1p1tvgo46u9rju5j"
)

HEADERS = {
    "Cookie": COOKIE,
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": f"{BASE_URL}/device/create",
}

def get_csrf_token():
    """ดึง CSRF token จากหน้า create"""
    session = requests.Session()
    resp = session.get(
        f"{BASE_URL}/device/create",
        headers=HEADERS,
        verify=False,
        timeout=15
    )
    soup = BeautifulSoup(resp.text, "html.parser")
    
    # หา CSRF token จาก meta tag
    meta = soup.find("meta", {"name": "csrf-token"})
    if meta:
        return meta.get("content"), session
    
    # หาจาก input hidden
    inp = soup.find("input", {"name": "_csrf-app_thesummercoffee"})
    if inp:
        return inp.get("value"), session
    
    return None, session

def create_device(data):
    """POST ข้อมูลอุปกรณ์เข้าระบบแจ้งซ่อม"""
    csrf_token, session = get_csrf_token()
    
    if not csrf_token:
        return False, "ไม่สามารถดึง CSRF token ได้"

    form_data = {
        "_csrf-app_thesummercoffee": csrf_token,
        "Device[device_id]":         data.get("device_id", ""),
        "Device[device_name]":       data.get("device_name", ""),
        "Device[device_brand]":      data.get("device_brand", ""),
        "Device[device_model]":      data.get("device_model", ""),
        "Device[serial_no]":         data.get("serial_no", ""),
        "Device[department_id]":     data.get("department_id", ""),
        "Device[device_type_id]":    data.get("device_type_id", ""),
        "Device[device_group_id]":   data.get("device_group_id", ""),
        "Device[employee_id]":       data.get("employee_id", ""),
        "Device[location]":          data.get("location", ""),
        "Device[date_use]":          data.get("date_use", ""),
        "Device[device_price]":      data.get("device_price", ""),
        "Device[device_docs]":       data.get("device_docs", ""),
        "Device[device_status]":     data.get("device_status", "1"),
    }

    resp = session.post(
        f"{BASE_URL}/device/create",
        data=form_data,
        headers={**HEADERS, "Content-Type": "application/x-www-form-urlencoded"},
        verify=False,
        allow_redirects=False,
        timeout=15
    )

    if resp.status_code in [200, 302]:
        return True, "บันทึกสำเร็จ"
    else:
        return False, f"Error: {resp.status_code}"

@app.route("/webhook/lark", methods=["POST"])
def lark_webhook():
    """รับข้อมูลจาก Lark แล้วส่งเข้าระบบแจ้งซ่อม"""
    try:
        payload = request.get_json()
        print(f"Received: {payload}")

        # Lark ส่งข้อมูลมาใน event.action.form_value (Lark Bot Form)
        # หรือ event.message (Lark Message)
        form_data = {}

        # กรณี Lark Approval / Form
        if "event" in payload:
            event = payload["event"]
            
            # กรณี Lark Bot ส่ง form
            if "action" in event:
                form = event["action"].get("form_value", {})
                form_data = {
                    "device_id":      form.get("device_id", ""),
                    "device_name":    form.get("device_name", ""),
                    "device_brand":   form.get("device_brand", ""),
                    "device_model":   form.get("device_model", ""),
                    "serial_no":      form.get("serial_no", ""),
                    "department_id":  form.get("department_id", ""),
                    "device_type_id": form.get("device_type_id", ""),
                    "device_group_id":form.get("device_group_id", ""),
                    "employee_id":    form.get("employee_id", ""),
                    "location":       form.get("location", ""),
                    "date_use":       form.get("date_use", ""),
                    "device_price":   form.get("device_price", ""),
                    "device_status":  form.get("device_status", "1"),
                }

        # กรณีส่งมาตรงๆ (test)
        elif "device_name" in payload:
            form_data = payload

        if not form_data.get("device_name"):
            return jsonify({"status": "error", "message": "ไม่พบข้อมูล device_name"}), 400

        success, message = create_device(form_data)

        if success:
            return jsonify({"status": "ok", "message": message}), 200
        else:
            return jsonify({"status": "error", "message": message}), 500

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
