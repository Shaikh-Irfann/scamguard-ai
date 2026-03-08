from google import genai
from PIL import Image
import os
from dotenv import load_dotenv
import io
from datetime import datetime

load_dotenv()

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))


def analyze_image(image_bytes):

    try:

        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

        # Get current system date
        today = datetime.now().strftime("%d %B %Y")

        prompt = f"""
You are an AI assistant specialized in detecting fake UPI payment screenshots used in financial scams.

IMPORTANT: Today's date is {today}. Do NOT treat 2025 transactions as future dates unless they are actually later than today.

Carefully analyze the uploaded screenshot.

Rules:

1. Do NOT assume the year or meaning from the UTR number.
2. However, check whether the UTR / Transaction ID appears complete and fully visible.
3. If the UTR number is partially hidden, cropped, blurred, or missing digits, treat it as suspicious.
4. If important fields are missing or edited, classify as WARNING or HIGH_RISK.
5. Screenshot may belong to apps like:
   - Google Pay
   - PhonePe
   - Paytm
   - BHIM
   - Bank UPI apps

Tasks:

Step 1 — Identify screen type:

Completed Payment Screen  
Payment Request Screen  
Payment Pending Screen  
Unknown / Suspicious Screen


Step 2 — Look for manipulation signs:

- edited numbers
- inconsistent fonts
- unusual spacing
- cropped UI edges
- mismatched UI colors
- fake success banners
- missing confirmation icons
- hidden or masked numbers


Step 3 — Extract details if visible:

UPI ID  
Amount  
Transaction Status  
UTR Number  
Transaction Date  
Transaction Time  
UPI App Name  


Step 4 — Validate UTR / Transaction ID:

Typical UPI transaction IDs usually contain **10–20 numeric characters**.

Check for the following issues:

• UTR partially hidden (e.g., ****1234)  
• UTR cropped or cut off  
• UTR shorter than expected  
• UTR missing digits  
• UTR replaced with symbols or text  

If the UTR is incomplete or not fully visible, classify as **WARNING or HIGH_RISK** depending on severity.


Step 5 — Logical checks:

- future transaction dates (only if after {today})
- extremely old screenshots reused
- request screen pretending to be payment
- missing UI elements expected in real apps


Step 6 — Risk classification:

SAFE
- Screenshot clearly shows a completed transaction
- UTR / Transaction ID appears complete
- UI layout consistent with real UPI apps
- No editing signs

WARNING
- Some information missing
- UTR partially hidden
- Screenshot cropped
- UI elements incomplete

HIGH_RISK
- Edited screenshot
- Fake confirmation screen
- Payment request disguised as payment
- UTR missing or heavily manipulated
- Logical inconsistencies


Return EXACTLY in this structure:

Screen Type:
Completed Payment / Request / Pending / Unknown

Extracted Details:
UPI ID:
Amount:
Transaction Status:
UTR:
Date:
Time:
App Name:

Risk Level:
SAFE / WARNING / HIGH_RISK

Reason:
Explain clearly why this classification was given.
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[prompt, image]
        )

        text = response.text.strip()

        if not text:
            return """
Screen Type:
Unknown

Extracted Details:
UPI ID:
Amount:
Transaction Status:
UTR:
Date:
Time:
App Name:

Risk Level:
WARNING

Reason:
The AI could not confidently analyze the screenshot.
"""

        return text

    except Exception as e:

        return f"""
Screen Type:
Unknown

Extracted Details:
UPI ID:
Amount:
Transaction Status:
UTR:
Date:
Time:
App Name:

Risk Level:
WARNING

Reason:
Image analysis failed due to an internal error.

Error:
{str(e)}
"""