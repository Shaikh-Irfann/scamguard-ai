import streamlit as st
import os
import tempfile
import validators
from google import genai
from gtts import gTTS
from openai_service import analyze_image
import whisper
from streamlit_mic_recorder import mic_recorder

# ---------------- PAGE CONFIG ----------------

st.set_page_config(page_title="ScamGuard AI", layout="wide")

# ---------------- API SETUP ----------------

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

whisper_model = whisper.load_model("base")

# ---------------- SESSION STATE ----------------

if "result" not in st.session_state:
    st.session_state.result = None

# ---------------- VOICE GENERATOR ----------------

def generate_voice(text, lang):

    tts = gTTS(text=text, lang=lang)

    file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")

    tts.save(file.name)

    return file.name


# ---------------- VOICE ALERT ----------------

def voice_warning(result, section):

    if "HIGH_RISK" not in result:
        return

    st.warning("⚠ Scam detected. Play voice warning")

    lang = st.selectbox(
        "Select Language",
        ["Hindi","Telugu","Kannada"],
        key=f"voice_lang_{section}"
    )

    if st.button("Play Voice Warning", key=f"voice_btn_{section}"):

        if lang == "Hindi":
            text = "सावधान, यह लेनदेन धोखाधड़ी हो सकता है।"
            code = "hi"

        elif lang == "Telugu":
            text = "జాగ్రత్త, ఇది మోసపూరిత లావాదేవీ కావచ్చు."
            code = "te"

        else:
            text = "ಎಚ್ಚರಿಕೆ, ಇದು ವಂಚನೆಯ ವ್ಯವಹಾರವಾಗಿರಬಹುದು."
            code = "kn"

        audio = generate_voice(text, code)

        st.audio(audio)


# ---------------- RISK METER ----------------

def show_risk_meter(result):

    if "HIGH_RISK" in result:
        percent = 90
        color = "red"
        label = "HIGH RISK"

    elif "WARNING" in result:
        percent = 60
        color = "orange"
        label = "WARNING"

    else:
        percent = 20
        color = "green"
        label = "SAFE"

    st.markdown("### Risk Level")

    st.markdown(
        f"""
        <div style="background:#1e293b;border-radius:10px;height:35px;">
            <div style="background:{color};width:{percent}%;height:35px;border-radius:10px;"></div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(f"### {label}")


# ---------------- URL SCANNER ----------------

def analyze_url(url):

    if not url.startswith("http"):
        url = "https://" + url

    prompt = f"""
Analyze this URL and determine if it could be a phishing or scam link.

URL: {url}

Return:

Risk Level: SAFE / WARNING / HIGH_RISK
Reason:
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    return response.text


# ---------------- VOICE SCAM DETECTOR ----------------

def analyze_voice(audio_bytes):

    temp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")

    temp.write(audio_bytes)

    result = whisper_model.transcribe(temp.name)

    transcript = result["text"]

    prompt = f"""
This is a phone call transcript.

Determine if it is a scam call.

Transcript:
{transcript}

Return:

Risk Level: SAFE / WARNING / HIGH_RISK
Reason:
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    return transcript, response.text


# ---------------- UI HEADER ----------------

st.markdown(
"<h1 style='text-align:center;'>🛡 ScamGuard AI</h1>",
unsafe_allow_html=True
)

st.markdown(
"<p style='text-align:center;color:#94a3b8;'>Detect scams from Screenshots, Messages, Voice Calls and URLs</p>",
unsafe_allow_html=True
)

# ---------------- TABS ----------------

tab1, tab2, tab3, tab4 = st.tabs([
"📸 Screenshot",
"💬 Message",
"🎤 Voice",
"🔗 URL"
])


# ---------------- SCREENSHOT TAB ----------------

with tab1:

    st.subheader("Screenshot Scam Detector")

    image = st.file_uploader(
        "Upload payment screenshot",
        type=["png","jpg","jpeg"]
    )

    if image:

        st.image(image)

        if st.button("Analyze Screenshot"):

            result = analyze_image(image.read())

            st.session_state.result = result

    if st.session_state.result:

        st.write(st.session_state.result)

        show_risk_meter(st.session_state.result)

        voice_warning(st.session_state.result, "screenshot")


# ---------------- MESSAGE TAB ----------------

with tab2:

    st.subheader("Message Scam Detector")

    msg = st.text_area("Paste suspicious message")

    if st.button("Analyze Message"):

        prompt = f"""
Determine if this message is a scam.

Message:
{msg}

Return:

Risk Level: SAFE / WARNING / HIGH_RISK
Reason:
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        st.session_state.result = response.text

    if st.session_state.result:

        st.write(st.session_state.result)

        show_risk_meter(st.session_state.result)

        voice_warning(st.session_state.result, "message")


# ---------------- VOICE TAB ----------------

with tab3:

    st.subheader("Voice Scam Detector")

    option = st.radio(
        "Choose Input Method",
        ["Upload Audio","Record Voice"]
    )

    if option == "Upload Audio":

        audio = st.file_uploader(
            "Upload audio",
            type=["mp3","wav","m4a","flac","ogg","webm"]
        )

        if audio:

            st.audio(audio)

            if st.button("Analyze Voice"):

                transcript, result = analyze_voice(audio.read())

                st.write("Transcript:", transcript)

                st.session_state.result = result

    else:

        rec = mic_recorder(start_prompt="Start Recording")

        if rec:

            st.audio(rec["bytes"])

            if st.button("Analyze Recorded Voice"):

                transcript, result = analyze_voice(rec["bytes"])

                st.write("Transcript:", transcript)

                st.session_state.result = result

    if st.session_state.result:

        st.write(st.session_state.result)

        show_risk_meter(st.session_state.result)

        voice_warning(st.session_state.result, "voice")


# ---------------- URL TAB ----------------

with tab4:

    st.subheader("URL Scam Detector")

    url = st.text_input("Paste suspicious URL")

    if st.button("Analyze URL"):

        if url:

            result = analyze_url(url)

            st.session_state.result = result

        else:

            st.error("Enter a URL")

    if st.session_state.result:

        st.write(st.session_state.result)

        show_risk_meter(st.session_state.result)

        voice_warning(st.session_state.result, "url")


# ---------------- FOOTER ----------------

st.markdown("""
<hr>
<center>
ScamGuard AI • Hackathon Project  
Built with ❤️ by Md Irfan
</center>
""", unsafe_allow_html=True)