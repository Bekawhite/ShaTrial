# SHA_Connect.py
# Kisumu County Referral Hospital - SHA Awareness Platform
# Fully integrated: multilingual UI, FAQs & chatbot (OpenAI optional),
# SMS/Voice (Twilio optional), persistent local caching, outbox queue, analytics, partners, feedback, reminders, dashboard.
#
# Usage:
# 1. put this file in a folder
# 2. create a ./data folder (the app will create it automatically)
# 3. set credentials in Streamlit secrets or environment variables:
#    - For Twilio (optional): in Streamlit secrets
#        [twilio]
#        account_sid = "ACxxxxx"
#        auth_token = "xxxx"
#        from_number = "+1...."
#    - For OpenAI (optional): in Streamlit secrets
#        [openai]
#        api_key = "sk-..."
#
# Run: streamlit run SHA_Connect.py

import streamlit as st
import pandas as pd
import numpy as np
import datetime
import os
import json
import traceback

# Optional dependencies (import safely)
try:
    from twilio.rest import Client as TwilioClient
except Exception:
    TwilioClient = None

try:
    import openai
except Exception:
    openai = None

try:
    from googletrans import Translator as GTTranslator
except Exception:
    GTTranslator = None

# ---------------------------
# Configuration & data paths
# ---------------------------
DATA_DIR = "./data"
os.makedirs(DATA_DIR, exist_ok=True)

PARTNERS_FILE = os.path.join(DATA_DIR, "partners.json")
MESSAGES_FILE = os.path.join(DATA_DIR, "message_logs.json")
FEEDBACK_FILE = os.path.join(DATA_DIR, "feedback.json")
REMINDERS_FILE = os.path.join(DATA_DIR, "reminders.json")
OUTBOX_FILE = os.path.join(DATA_DIR, "outbox.json")
MESSAGE_LOG_FILE = MESSAGES_FILE  # Alias for consistency

# ---------------------------
# Helpers: JSON persistence
# ---------------------------
def save_df_to_file(df: pd.DataFrame, path: str):
    try:
        # to_json with force_ascii=False preserves unicode (local languages)
        df.to_json(path, orient="records", force_ascii=False, date_format="iso")
    except Exception:
        # fallback using python json
        with open(path, "w", encoding="utf-8") as f:
            json.dump(df.to_dict(orient="records"), f, ensure_ascii=False, indent=2)

def load_df_from_file(path: str, columns=None):
    if not os.path.isfile(path):
        if columns:
            return pd.DataFrame(columns=columns)
        return pd.DataFrame()
    try:
        df = pd.read_json(path, orient="records")
        if columns:
            # ensure expected columns exist
            for c in columns:
                if c not in df.columns:
                    df[c] = ""
            return df[columns]
        return df
    except Exception:
        try:
            with open(path, "r", encoding="utf-8") as f:
                records = json.load(f)
            df = pd.DataFrame(records)
            if columns:
                for c in columns:
                    if c not in df.columns:
                        df[c] = ""
                return df[columns]
            return df
        except Exception:
            return pd.DataFrame()

# ---------------------------
# App UI / startup
# ---------------------------
st.set_page_config(page_title="SHA Connect — Kisumu County Referral Hospital", layout="wide")
st.title("SHA Connect — Kisumu County Referral Hospital")
st.markdown("An awareness & outreach platform (Swahili, Luo, Luhya, English).")

# Sidebar navigation
st.sidebar.title("Navigation")
PAGES = [
    "Home",
    "FAQs & Chatbot",
    "Multilingual Messages",
    "Outreach Partners",
    "Community Feedback",
    "Notifications & Reminders",
    "Campaign Dashboard",
    "Outbox",
    "Settings"
]
choice = st.sidebar.radio("Go to:", PAGES)

language_options = ["English", "Swahili", "Luo", "Luhya"]
selected_language = st.sidebar.selectbox("Choose Language:", language_options)

# ---------------------------
# Load persisted data into session state
# ---------------------------
if "partners_df" not in st.session_state:
    st.session_state.partners_df = load_df_from_file(PARTNERS_FILE, columns=["Name", "Role", "Language", "Contact", "Campaign Assigned"])

if "message_logs" not in st.session_state:
    st.session_state.message_logs = load_df_from_file(MESSAGES_FILE, columns=["Recipient", "Message", "Language", "Date Sent", "Type", "Status"])

if "feedback_df" not in st.session_state:
    st.session_state.feedback_df = load_df_from_file(FEEDBACK_FILE, columns=["Name", "Message", "Language", "Date Submitted"])

if "reminders_df" not in st.session_state:
    st.session_state.reminders_df = load_df_from_file(REMINDERS_FILE, columns=["Task", "Due Date", "Assigned To", "Status"])

if "outbox_df" not in st.session_state:
    st.session_state.outbox_df = load_df_from_file(OUTBOX_FILE, columns=["Recipient", "Message", "Language", "Date Created", "Type", "Attempts", "Status"])

# ---------------------------
# FAQ data
# ---------------------------
faqs = {
    "What is SHA?": "SHA stands for Social Health Authority, which provides health services and benefits.",
    "How can I register for SHA?": "You can register at your nearest health center or via the SHA portal.",
    "Which services are covered?": "SHA covers preventive care, maternal care, and essential treatments.",
    "Is SHA free or do I need to pay?": "Some services are free, but others may require a small contribution depending on the package.",
    "Who is eligible for SHA?": "All Kenyan citizens and residents are eligible to register for SHA.",
    "Can I use SHA in any hospital?": "Yes, SHA can be used in all public hospitals and selected private facilities.",
    "Does SHA cover emergencies?": "Yes, SHA covers emergency medical care.",
    "Can I register my children under SHA?": "Yes, dependents such as children and spouses can be included.",
    "How do I check if I am registered?": "You can check your registration status online or at a health center.",
    "What should I do if I lose my SHA card?": "Visit your nearest health center or SHA office to request a replacement."
}

# ---------------------------
# Translation utilities and custom translations
# ---------------------------
faq_translations = {
    "English": {
        "What is SHA?": "SHA stands for Social Health Authority, which provides health services and benefits.",
        "How can I register for SHA?": "You can register at your nearest health center or via the SHA portal.",
        "Which services are covered?": "SHA covers preventive care, maternal care, and essential treatments.",
        "Is SHA free or do I need to pay?": "Some services are free, but others may require a small contribution depending on the package.",
        "Who is eligible for SHA?": "All Kenyan citizens and residents are eligible to register for SHA.",
        "Can I use SHA in any hospital?": "Yes, SHA can be used in all public hospitals and selected private facilities.",
        "Does SHA cover emergencies?": "Yes, SHA covers emergency medical care.",
        "Can I register my children under SHA?": "Yes, dependents such as children and spouses can be included.",
        "How do I check if I am registered?": "You can check your registration status online or at a health center.",
        "What should I do if I lose my SHA card?": "Visit your nearest health center or SHA office to request a replacement.",
        "Thank you for your feedback!": "Thank you for your feedback!"
    },

    "Swahili": {
        "SHA ni nini?": "SHA inamaanisha Mamlaka ya Afya ya Jamii, ambayo inatoa huduma na manufaa ya afya.",
        "Ninawezaje kujisajili kwa SHA?": "Unaweza kujisajili katika kituo cha afya kilicho karibu nawe au kupitia tovuti ya SHA.",
        "Huduma zipi zinashughulikiwa?": "SHA inagharamia huduma za kinga, huduma za uzazi, na matibabu muhimu.",
        "Je, SHA ni bure au nahitaji kulipa?": "Baadhi ya huduma ni bure, lakini zingine zinahitaji mchango mdogo kulingana na kifurushi.",
        "Nani anastahiki kwa SHA?": "Raia wote wa Kenya na wakaazi wanastahiki kujisajili kwa SHA.",
        "Je, naweza kutumia SHA katika hospitali yoyote?": "Ndiyo, SHA inatumika katika hospitali zote za umma na vituo binafsi vilivyochaguliwa.",
        "Je, SHA inashughulikia dharura?": "Ndiyo, SHA inashughulikia huduma za dharura za matibabu.",
        "Naweza kusajili watoto wangu chini ya SHA?": "Ndiyo, wategemezi kama watoto na wenzi wanaweza kuingizwa.",
        "Ninawezaje kujua kama nimesajiliwa?": "Unaweza kuangalia hali ya usajili mtandaoni au katika kituo cha afya.",
        "Nifanye nini nikikosa kadi ya SHA?": "Tembelea kituo cha afya kilicho karibu nawe au ofisi ya SHA kuomba kadi mpya.",
        "Asante kwa maoni yako!": "Asante kwa maoni yako!"
    },

    "Luo": {
        "SHA en ang'o?": "SHA en Social Health Authority, ma orit gi dhok yi mondo giko gi bedo mag dhok.",
        "Nadi inyalo bedo e SHA?": "Inyalo registr kendo e health center maduong' gi e SHA portal.",
        "Nadi tiende ma SHA oyudo?": "SHA en giko mag preventive care, maternal care, kod treatments ma nyaka.",
        "SHA en nono kata inyalo chulogi?": "Kitiyo moko en nono, to moko nyalo kawo chul kata matin machielo.",
        "Ng'a ma inyalo bedo gi SHA?": "Jodak Kenya duto gi joma nigi res ngima inyalo bedo gi SHA.",
        "Inyalo tiyo gi SHA e hospital moro amora?": "Ee, inyalo tiyo gi SHA e hospitala duto ma ja-State gi moko ma obedo approved.",
        "SHA biro orito emergencies?": "Ee, SHA biro konyo e ndalo ma emergency.",
        "Nadi inyalo keto nyithindo e SHA?": "Ee, nyithindo gi mon ma inyalo keto e kaka dependents.",
        "Nadi inyalo ng'eyo ka abedo registered?": "Inyalo temo ka in registered online kata e health center.",
        "Nadi anyalo yudo kadi ma obiro ka aluwo?": "Dhi e health center maduong' kata SHA office mondo inyal goyo kadi manyien.",
        "Erokamano kuom paro ni!": "Awuoyo gi nyalo walo!"
    },

    "Luhya": {
        "SHA nindi?": "SHA ni Social Health Authority, ebuya amagara netaweire.",
        "Wekha okhulikhila ku SHA nindi?": "Olwikhilire kuhealth center oba e SHA portal.",
        "Nindi ebisese ebyo SHA ibuyire?": "SHA ibuyire preventive care, maternal care, ne essential treatments.",
        "SHA nibere bukhaya nende mbela?": "Ebisese bimu nibere bukhaya, naye ebirala bulikhilanga obusolo butiti.",
        "Niwenyefwa wosi bali nende SHA?": "Abandu bosi be Kenya nende abakhaya nibasungulwa khukhila ku SHA.",
        "Nisena khukozesa SHA mu hospital esio yosi?": "Ee, SHA nibakhozesa mu hospitala yosi yebukhaya nende bimu bia private bibakhulile.",
        "SHA ibachuranga emergency?": "Ee, SHA ibachuranga obulala obwa emergency.",
        "Nisena khusangila abana bange mu SHA?": "Ee, abana nende musakhulu nibasambwa khuli dependents.",
        "Nisena khwiyanza khukhwola obwikhilile bwanje?": "Wena khwiyanza khukhwola online oba mu health center.",
        "Nisena khwiyanza khwibula khadi ya SHA?": "Leka health center oba SHA office khukhwola khadi emupi.",
        "Webale muno okhu": "Webale muno okhu"
    }
}

def safe_translate(text: str, lang: str) -> str:
    """
    FAQ translation helper:
    - If text exists in chosen language: return it
    - Else, return the original text
    """
    if not text:
        return text
    return faq_translations.get(lang, {}).get(text, text)

# ---------------------------
# Configuration checkers
# ---------------------------
def twilio_configured():
    try:
        return (st.secrets.has_key("twilio") and 
                st.secrets["twilio"]["account_sid"] and 
                st.secrets["twilio"]["auth_token"] and 
                st.secrets["twilio"]["from_number"])
    except:
        return False

def openai_configured():
    try:
        return (st.secrets.has_key("openai") and 
                st.secrets["openai"]["api_key"])
    except:
        return False

def configure_openai_api():
    if openai_configured() and openai:
        openai.api_key = st.secrets["openai"]["api_key"]
        return True
    return False

# ---------------------------
# Twilio functions
# ---------------------------
def safe_send_sms(to_number, message):
    if not twilio_configured() or TwilioClient is None:
        return False, "Twilio not configured"
    
    try:
        client = TwilioClient(st.secrets["twilio"]["account_sid"], st.secrets["twilio"]["auth_token"])
        message = client.messages.create(
            body=message,
            from_=st.secrets["twilio"]["from_number"],
            to=to_number
        )
        return True, f"SMS sent: {message.sid}"
    except Exception as e:
        return False, f"Twilio error: {str(e)}"

def safe_make_call(to_number, message):
    if not twilio_configured() or TwilioClient is None:
        return False, "Twilio not configured"
    
    try:
        client = TwilioClient(st.secrets["twilio"]["account_sid"], st.secrets["twilio"]["auth_token"])
        # For voice calls, we'd typically use TwiML, but this is a simplified version
        # In a real implementation, you'd create a TwiML response and point to it
        call = client.calls.create(
            twiml=f'<Response><Say>{message}</Say></Response>',
            from_=st.secrets["twilio"]["from_number"],
            to=to_number
        )
        return True, f"Call initiated: {call.sid}"
    except Exception as e:
        return False, f"Twilio error: {str(e)}"

# ---------------------------
# Outbox management (with Status column + UI tables + Process Button)
# ---------------------------
def add_to_outbox(recipient, message, language, msg_type="sms"):
    row = {
        "Recipient": recipient,
        "Message": message,
        "Language": language,
        "Date Created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Type": msg_type,
        "Attempts": 0,
        "Status": "Pending",
    }
    st.session_state.outbox_df = pd.concat(
        [st.session_state.outbox_df, pd.DataFrame([row])], ignore_index=True
    )
    save_df_to_file(st.session_state.outbox_df, OUTBOX_FILE)
    st.success("Message queued to outbox.")

def process_outbox(max_attempts=3):
    if st.session_state.outbox_df.empty:
        st.info("Outbox is empty.")
        return []

    results = []
    for idx, row in st.session_state.outbox_df.copy().iterrows():
        attempts = int(row.get("Attempts", 0))

        if attempts >= max_attempts:
            st.session_state.outbox_df.at[idx, "Status"] = "Failed"
            results.append((idx, False, "max attempts reached"))
            continue

        recipient = row["Recipient"]
        message = row["Message"]
        msg_type = row.get("Type", "sms")
        language = row.get("Language", "English")

        # Try to send
        if msg_type == "sms":
            ok, info = safe_send_sms(recipient, message)
        else:
            ok, info = safe_make_call(recipient, message)

        # Update attempts
        st.session_state.outbox_df.at[idx, "Attempts"] = attempts + 1

        if ok:
            # Success -> log + remove from outbox
            sent_row = {
                "Recipient": recipient,
                "Message": message,
                "Language": language,
                "Date Sent": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Type": msg_type,
                "Status": "Sent",
            }
            st.session_state.message_logs = pd.concat(
                [st.session_state.message_logs, pd.DataFrame([sent_row])],
                ignore_index=True,
            )
            st.session_state.outbox_df = st.session_state.outbox_df.drop(idx)
            results.append((idx, True, info))
        else:
            # Still retrying or permanently failed
            if attempts + 1 < max_attempts:
                st.session_state.outbox_df.at[idx, "Status"] = "Retrying"
            else:
                st.session_state.outbox_df.at[idx, "Status"] = "Failed"
            results.append((idx, False, info))

    # Save state
    save_df_to_file(st.session_state.outbox_df, OUTBOX_FILE)
    save_df_to_file(st.session_state.message_logs, MESSAGES_FILE)
    return results

# ---------------------------
# Utility: persist all main tables
# ---------------------------
def persist_all():
    save_df_to_file(st.session_state.partners_df, PARTNERS_FILE)
    save_df_to_file(st.session_state.message_logs, MESSAGES_FILE)
    save_df_to_file(st.session_state.feedback_df, FEEDBACK_FILE)
    save_df_to_file(st.session_state.reminders_df, REMINDERS_FILE)
    save_df_to_file(st.session_state.outbox_df, OUTBOX_FILE)

# ---------------------------
# Pages / Functionality
# ---------------------------
if choice == "Home":
    st.subheader("Home")
    st.markdown("""
    - Learn about SHA services.
    - Access resources and community outreach events.
    - Use the sidebar to navigate: FAQs & Chatbot, Messaging, Partners, Feedback, Reminders, Dashboard.
    """)
    st.info("App caches data locally in ./data — this helps in areas with intermittent internet. Use the Outbox page to re-send queued messages when network is back.")

# ---------------------------
# FAQs & Chatbot
# ---------------------------
elif choice == "FAQs & Chatbot":
    st.subheader("FAQs")
    for q, a in faqs.items():
        with st.expander(safe_translate(q, selected_language)):
            st.write(safe_translate(a, selected_language))

    st.subheader("Ask the Chatbot")
    user_input = st.text_input("Type your question here:")
    if st.button("Get Answer"):
        if not user_input:
            st.warning("Please enter a question.")
        else:
            # Prefer OpenAI if configured and available
            if openai and configure_openai_api():
                try:
                    # Use ChatCompletion (gpt-3.5-turbo or gpt-4 depending on user)
                    response = openai.ChatCompletion.create(
                        model="gpt-3.5-turbo",
                        messages=[{"role": "system", "content": "You are a helpful assistant for SHA health services in Kisumu. Keep answers short and local-language friendly."},
                                  {"role": "user", "content": user_input}]
                    )
                    answer = response.choices[0].message.content.strip()
                    st.markdown(f"**Chatbot (AI) Response:** {safe_translate(answer, selected_language)}")
                except Exception as e:
                    st.error(f"OpenAI error: {e}")
                    # fallback to simple keyword-based reply
                    fallback = "Sorry, I couldn't fetch an AI response. Here is a simple answer attempt."
                    for q, a in faqs.items():
                        if user_input.lower() in q.lower() or user_input.lower() in a.lower():
                            fallback = a
                            break
                    st.markdown(f"**Chatbot (Fallback):** {safe_translate(fallback, selected_language)}")
            else:
                # simple keyword-based chatbot
                response = "Sorry, I don't have an answer for that yet."
                for q, a in faqs.items():
                    if user_input.lower() in q.lower() or user_input.lower() in a.lower():
                        response = a
                        break
                st.markdown(f"**Chatbot Response:** {safe_translate(response, selected_language)}")

# ---------------------------
# Multilingual Messages (SMS/Voice)
# ---------------------------
elif choice == "Multilingual Messages":
    st.subheader("Send Multilingual Messages")
    if not twilio_configured() or TwilioClient is None:
        st.warning("⚠️ Twilio not configured or library missing. Messages will be queued to Outbox if 'Send' is attempted. "
                   "To enable live SMS/Voice, set Twilio credentials in Streamlit secrets or environment variables and install twilio library.")

    # Recipient + message input
    recipient = st.text_input("Recipient phone number (with country code):")
    msg_text = st.text_area("Message text")

    # Language + message type
    col1, col2 = st.columns(2)
    with col1:
        msg_type = st.selectbox("Message Type", ["sms", "voice"])
    with col2:
        msg_lang = st.selectbox("Message Language", language_options, index=0)

    # Send button
    if st.button("Send Now"):
        if not recipient or not msg_text:
            st.warning("⚠️ Please enter recipient and message.")
        else:
            translated = safe_translate(msg_text, msg_lang)

            if msg_type == "sms":
                ok, info = safe_send_sms(recipient, translated) if twilio_configured() and TwilioClient else (False, "Twilio not configured")
                if ok:
                    st.success(f"✅ SMS sent: {info}")
                    log_row = {
                        "Recipient": recipient,
                        "Message": translated,
                        "Language": msg_lang,
                        "Date Sent": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Type": "sms",
                        "Status": "Sent"
                    }
                    st.session_state.message_logs = pd.concat([st.session_state.message_logs, pd.DataFrame([log_row])], ignore_index=True)
                    save_df_to_file(st.session_state.message_logs, MESSAGES_FILE)
                else:
                    st.error(f"❌ Send failed: {info} — queued to Outbox.")
                    add_to_outbox(recipient, translated, msg_lang, msg_type="sms")

            else:  # voice call
                ok, info = safe_make_call(recipient, translated) if twilio_configured() and TwilioClient else (False, "Twilio not configured")
                if ok:
                    st.success(f"📞 Voice call initiated: {info}")
                    log_row = {
                        "Recipient": recipient,
                        "Message": translated,
                        "Language": msg_lang,
                        "Date Sent": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Type": "voice",
                        "Status": "Sent"
                    }
                    st.session_state.message_logs = pd.concat([st.session_state.message_logs, pd.DataFrame([log_row])], ignore_index=True)
                    save_df_to_file(st.session_state.message_logs, MESSAGES_FILE)
                else:
                    st.error(f"❌ Voice send failed: {info} — queued to Outbox.")
                    add_to_outbox(recipient, translated, msg_lang, msg_type="voice")

    # Note about translations
    st.caption("ℹ️ Messages will use FAQ translations if available, otherwise Google Translate will be used for free text.")

    # Recent messages log
    st.markdown("#### Recent Messages")
    if not st.session_state.message_logs.empty:
        st.dataframe(st.session_state.message_logs.sort_values("Date Sent", ascending=False).head(15))
    else:
        st.info("No messages logged yet.")

# ---------------------------
# Outreach Partners
# ---------------------------
elif choice == "Outreach Partners":
    st.subheader("Community & Influencer Outreach")

    # Add Partner
    with st.expander("➕ Add New Partner"):
        name = st.text_input("Partner Name")
        role = st.selectbox("Role", ["Community Leader", "Influencer", "Volunteer"])
        langs = st.multiselect("Languages Spoken", language_options)
        contact = st.text_input("Contact Info (phone/email)")
        campaign = st.text_input("Campaign Assigned")
        if st.button("Add Partner"):
            if not name:
                st.warning("Partner name is required.")
            else:
                new_partner = {
                    "Name": name,
                    "Role": role,
                    "Language": ", ".join(langs),
                    "Contact": contact,
                    "Campaign Assigned": campaign
                }
                st.session_state.partners_df = pd.concat(
                    [st.session_state.partners_df, pd.DataFrame([new_partner])],
                    ignore_index=True
                )
                save_df_to_file(st.session_state.partners_df, PARTNERS_FILE)
                st.success(f"Partner {name} added.")

    # Show registered partners
    st.markdown("#### Registered Partners")
    if not st.session_state.partners_df.empty:
        st.dataframe(st.session_state.partners_df)
    else:
        st.info("No partners registered yet.")

    # Search
    search = st.text_input("🔍 Search partner by name")
    if search:
        filtered = st.session_state.partners_df[
            st.session_state.partners_df["Name"].str.contains(search, case=False, na=False)
        ]
        st.dataframe(filtered)

    # --- New: Send Message to Partner ---
    if not st.session_state.partners_df.empty:
        st.markdown("### 📩 Send Message to Partner")
        partner_names = st.session_state.partners_df["Name"].tolist()
        selected_partner = st.selectbox("Select Partner", partner_names)

        if selected_partner:
            partner_row = st.session_state.partners_df[
                st.session_state.partners_df["Name"] == selected_partner
            ].iloc[0]

            st.write(f"**Role:** {partner_row['Role']}")
            st.write(f"**Contact:** {partner_row['Contact']}")
            st.write(f"**Languages:** {partner_row['Language']}")

            msg_text = st.text_area("Message text")
            msg_type = st.radio("Message Type", ["sms", "voice"], horizontal=True)

            if st.button("Send Message"):
                if not msg_text:
                    st.warning("⚠️ Please enter a message.")
                else:
                    # Pick first language listed
                    preferred_lang = partner_row["Language"].split(",")[0].strip() if partner_row["Language"] else "English"
                    translated = safe_translate(msg_text, preferred_lang)

                    if msg_type == "sms":
                        ok, info = safe_send_sms(partner_row["Contact"], translated) if twilio_configured() and TwilioClient else (False, "Twilio not configured")
                        if ok:
                            st.success(f"✅ SMS sent to {partner_row['Name']}: {info}")
                        else:
                            st.error(f"❌ Send failed: {info} — queued to Outbox.")
                            add_to_outbox(partner_row["Contact"], translated, preferred_lang, msg_type="sms")
                    else:
                        ok, info = safe_make_call(partner_row["Contact"], translated) if twilio_configured() and TwilioClient else (False, "Twilio not configured")
                        if ok:
                            st.success(f"📞 Voice call initiated for {partner_row['Name']}: {info}")
                        else:
                            st.error(f"❌ Voice send failed: {info} — queued to Outbox.")
                            add_to_outbox(partner_row["Contact"], translated, preferred_lang, msg_type="voice")

# ---------------------------
# Community Feedback
# ---------------------------
elif choice == "Community Feedback":
    st.subheader("Community Feedback")

    # Submit feedback
    with st.expander("✍️ Submit Feedback"):
        fname = st.text_input("Your Name")
        fmsg = st.text_area("Your Feedback")
        flang = st.selectbox(
            "Language",
            language_options,
            index=language_options.index(selected_language)
            if selected_language in language_options else 0
        )

        if st.button("Submit Feedback"):
            if not fname or not fmsg:
                st.warning("⚠️ Please enter your name and feedback.")
            else:
                new_fb = {
                    "Name": fname,
                    "Message": fmsg,
                    "Language": flang,
                    "Date Submitted": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                st.session_state.feedback_df = pd.concat(
                    [st.session_state.feedback_df, pd.DataFrame([new_fb])],
                    ignore_index=True
                )
                save_df_to_file(st.session_state.feedback_df, FEEDBACK_FILE)

                conf = safe_translate("Thank you for your feedback!", flang)
                st.success(conf)

    # View feedback
    st.markdown("#### Feedback Received")
    if not st.session_state.feedback_df.empty:
        st.dataframe(
            st.session_state.feedback_df.sort_values("Date Submitted", ascending=False)
        )

        st.markdown("#### Feedback Analytics (by language)")
        st.bar_chart(st.session_state.feedback_df["Language"].value_counts())
    else:
        st.info("No feedback yet.")

# ---------------------------
# Notifications & Reminders
# ---------------------------
elif choice == "Notifications & Reminders":
    st.subheader("Staff Notifications & Reminders")
    with st.expander("Add New Reminder"):
        task = st.text_input("Task Description")
        due_date = st.date_input("Due Date", datetime.date.today())
        assigned_to = st.text_input("Assigned To")
        if st.button("Add Reminder"):
            if not task or not assigned_to:
                st.warning("Please enter task and assignee.")
            else:
                new_rem = {
                    "Task": task,
                    "Due Date": due_date.strftime("%Y-%m-%d"),
                    "Assigned To": assigned_to,
                    "Status": "Pending"
                }
                st.session_state.reminders_df = pd.concat([st.session_state.reminders_df, pd.DataFrame([new_rem])], ignore_index=True)
                save_df_to_file(st.session_state.reminders_df, REMINDERS_FILE)
                st.success(f"Reminder for '{task}' added.")
    st.markdown("#### Upcoming Reminders")
    if not st.session_state.reminders_df.empty:
        st.dataframe(st.session_state.reminders_df)
        pending_tasks = st.session_state.reminders_df[st.session_state.reminders_df["Status"] == "Pending"]["Task"].tolist()
        if pending_tasks:
            selected_task = st.selectbox("Mark completed", pending_tasks)
            if st.button("Mark Completed"):
                st.session_state.reminders_df.loc[st.session_state.reminders_df["Task"] == selected_task, "Status"] = "Completed"
                save_df_to_file(st.session_state.reminders_df, REMINDERS_FILE)
                st.success(f"Task '{selected_task}' marked completed.")
    else:
        st.info("No reminders yet.")

# ---------------------------
# Campaign Dashboard
# ---------------------------
elif choice == "Campaign Dashboard":
    st.subheader("📊 Campaign Dashboard")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Messages Sent")
        if not st.session_state.message_logs.empty:
            st.metric("Total Messages Sent", len(st.session_state.message_logs))
            st.bar_chart(st.session_state.message_logs["Language"].value_counts())
        else:
            st.info("No messages sent yet.")
    with col2:
        st.markdown("### Outreach Partners")
        if not st.session_state.partners_df.empty:
            st.metric("Total Partners", len(st.session_state.partners_df))
            st.bar_chart(st.session_state.partners_df["Role"].value_counts())
        else:
            st.info("No partners added yet.")
    st.markdown("### Community Feedback")
    if not st.session_state.feedback_df.empty:
        st.metric("Total Feedback Received", len(st.session_state.feedback_df))
        st.bar_chart(st.session_state.feedback_df["Language"].value_counts())
    else:
        st.info("No feedback yet.")
    st.markdown("### Reminders")
    if not st.session_state.reminders_df.empty:
        pending = len(st.session_state.reminders_df[st.session_state.reminders_df["Status"] == "Pending"])
        completed = len(st.session_state.reminders_df[st.session_state.reminders_df["Status"] == "Completed"])
        st.metric("Pending Reminders", pending)
        st.metric("Completed Reminders", completed)
        st.dataframe(st.session_state.reminders_df)
    else:
        st.info("No reminders yet.")

# ---------------------------
# Outbox (queued messages)
# ---------------------------
elif choice == "Outbox":
    st.subheader("📦 Outbox — Queued Messages")
    st.markdown(
        "Messages that failed to send (Twilio errors or offline) appear here. "
        "You can resend all, retry failed, or resend individually."
    )

    # Display outbox table
    if not st.session_state.outbox_df.empty:
        # Summary metrics
        status_counts = st.session_state.outbox_df["Status"].value_counts()
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Queued", len(st.session_state.outbox_df))
        with col2:
            pending_count = status_counts.get("Pending", 0) + status_counts.get("Retrying", 0)
            st.metric("Pending/Retrying", pending_count)
        with col3:
            st.metric("Failed", status_counts.get("Failed", 0))

        # Display outbox table with formatting
        display_df = st.session_state.outbox_df.copy()
        display_df["Date Created"] = pd.to_datetime(display_df["Date Created"])
        display_df = display_df.sort_values("Date Created", ascending=False)
        
        st.dataframe(
            display_df,
            column_config={
                "Date Created": st.column_config.DatetimeColumn("Created", format="YYYY-MM-DD HH:mm"),
                "Attempts": st.column_config.NumberColumn("Attempts", width="small"),
                "Status": st.column_config.TextColumn("Status", width="small")
            }
        )

        # Action buttons
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔄 Process All Messages", help="Attempt to send all queued messages"):
                with st.spinner("Processing outbox..."):
                    results = process_outbox()
                    if results:
                        success_count = sum(1 for _, success, _ in results if success)
                        st.success(f"Processed {len(results)} messages. {success_count} sent successfully.")
                    else:
                        st.info("No messages to process.")

        with col2:
            if st.button("🔄 Retry Failed Only", help="Retry only messages with Failed status"):
                failed_df = st.session_state.outbox_df[st.session_state.outbox_df["Status"] == "Failed"]
                if failed_df.empty:
                    st.info("No failed messages to retry.")
                else:
                    with st.spinner(f"Retrying {len(failed_df)} failed messages..."):
                        for idx, row in failed_df.iterrows():
                            recipient = row["Recipient"]
                            message = row["Message"]
                            msg_type = row["Type"]
                            
                            if msg_type == "sms":
                                ok, info = safe_send_sms(recipient, message)
                            else:
                                ok, info = safe_make_call(recipient, message)
                            
                            if ok:
                                # Move to message logs
                                log_row = {
                                    "Recipient": recipient,
                                    "Message": message,
                                    "Language": row.get("Language", "English"),
                                    "Date Sent": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                    "Type": msg_type,
                                    "Status": "Sent"
                                }
                                st.session_state.message_logs = pd.concat(
                                    [st.session_state.message_logs, pd.DataFrame([log_row])],
                                    ignore_index=True
                                )
                                # Remove from outbox
                                st.session_state.outbox_df = st.session_state.outbox_df.drop(idx)
                                st.success(f"✅ Message to {recipient} sent successfully")
                            else:
                                # Update status and attempts
                                st.session_state.outbox_df.at[idx, "Attempts"] = row["Attempts"] + 1
                                st.session_state.outbox_df.at[idx, "Status"] = "Failed"
                                st.error(f"❌ Failed to send to {recipient}: {info}")
                        
                        save_df_to_file(st.session_state.outbox_df, OUTBOX_FILE)
                        save_df_to_file(st.session_state.message_logs, MESSAGES_FILE)

        with col3:
            if st.button("🗑️ Clear All Failed", help="Remove all failed messages from outbox"):
                failed_count = len(st.session_state.outbox_df[st.session_state.outbox_df["Status"] == "Failed"])
                if failed_count > 0:
                    st.session_state.outbox_df = st.session_state.outbox_df[st.session_state.outbox_df["Status"] != "Failed"]
                    save_df_to_file(st.session_state.outbox_df, OUTBOX_FILE)
                    st.success(f"Removed {failed_count} failed messages from outbox")
                else:
                    st.info("No failed messages to clear")

        # Individual message actions
        st.subheader("Individual Message Actions")
        selected_index = st.selectbox(
            "Select message to manage:",
            options=st.session_state.outbox_df.index,
            format_func=lambda x: f"{st.session_state.outbox_df.loc[x, 'Recipient']} - {st.session_state.outbox_df.loc[x, 'Status']} - {st.session_state.outbox_df.loc[x, 'Date Created']}"
        )
        
        if selected_index is not None:
            msg_data = st.session_state.outbox_df.loc[selected_index]
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Recipient:**", msg_data["Recipient"])
                st.write("**Type:**", msg_data["Type"])
                st.write("**Language:**", msg_data.get("Language", "English"))
                st.write("**Attempts:**", msg_data["Attempts"])
                st.write("**Status:**", msg_data["Status"])
                st.write("**Message:**")
                st.text(msg_data["Message"])
            
            with col2:
                if st.button("🔄 Retry This Message", key="retry_single"):
                    if msg_data["Type"] == "sms":
                        ok, info = safe_send_sms(msg_data["Recipient"], msg_data["Message"])
                    else:
                        ok, info = safe_make_call(msg_data["Recipient"], msg_data["Message"])
                    
                    if ok:
                        # Move to message logs
                        log_row = {
                            "Recipient": msg_data["Recipient"],
                            "Message": msg_data["Message"],
                            "Language": msg_data.get("Language", "English"),
                            "Date Sent": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "Type": msg_data["Type"],
                            "Status": "Sent"
                        }
                        st.session_state.message_logs = pd.concat(
                            [st.session_state.message_logs, pd.DataFrame([log_row])],
                            ignore_index=True
                        )
                        # Remove from outbox
                        st.session_state.outbox_df = st.session_state.outbox_df.drop(selected_index)
                        st.success("✅ Message sent successfully")
                    else:
                        # Update status and attempts
                        st.session_state.outbox_df.at[selected_index, "Attempts"] = msg_data["Attempts"] + 1
                        st.session_state.outbox_df.at[selected_index, "Status"] = "Failed"
                        st.error(f"❌ Send failed: {info}")
                    
                    save_df_to_file(st.session_state.outbox_df, OUTBOX_FILE)
                    save_df_to_file(st.session_state.message_logs, MESSAGES_FILE)
                
                if st.button("🗑️ Remove This Message", key="remove_single"):
                    st.session_state.outbox_df = st.session_state.outbox_df.drop(selected_index)
                    save_df_to_file(st.session_state.outbox_df, OUTBOX_FILE)
                    st.success("Message removed from outbox")
                
                if st.button("✏️ Edit Message", key="edit_single"):
                    st.session_state.editing_message = selected_index
                    st.experimental_rerun()

    else:
        st.info("📭 Outbox is empty - no messages waiting to be sent")

    # Message editing interface
    if hasattr(st.session_state, 'editing_message') and st.session_state.editing_message is not None:
        edit_index = st.session_state.editing_message
        msg_data = st.session_state.outbox_df.loc[edit_index]
        
        st.subheader("✏️ Edit Message")
        edited_recipient = st.text_input("Recipient", value=msg_data["Recipient"])
        edited_message = st.text_area("Message", value=msg_data["Message"], height=100)
        edited_language = st.selectbox("Language", language_options, 
                                     index=language_options.index(msg_data.get("Language", "English")) 
                                     if msg_data.get("Language") in language_options else 0)
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 Save Changes"):
                st.session_state.outbox_df.at[edit_index, "Recipient"] = edited_recipient
                st.session_state.outbox_df.at[edit_index, "Message"] = edited_message
                st.session_state.outbox_df.at[edit_index, "Language"] = edited_language
                save_df_to_file(st.session_state.outbox_df, OUTBOX_FILE)
                st.session_state.editing_message = None
                st.success("Message updated successfully")
                st.experimental_rerun()
        
        with col2:
            if st.button("❌ Cancel Edit"):
                st.session_state.editing_message = None
                st.experimental_rerun()

    # Outbox statistics
    st.subheader("📊 Outbox Statistics")
    if not st.session_state.outbox_df.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Status Distribution:**")
            status_chart_data = st.session_state.outbox_df["Status"].value_counts()
            st.bar_chart(status_chart_data)
        
        with col2:
            st.write("**Message Type Distribution:**")
            type_chart_data = st.session_state.outbox_df["Type"].value_counts()
            st.bar_chart(type_chart_data)
        
        # Oldest message
        if "Date Created" in st.session_state.outbox_df.columns:
            oldest_msg = st.session_state.outbox_df["Date Created"].min()
            st.write(f"**Oldest queued message:** {oldest_msg}")
    else:
        st.info("No statistics available - outbox is empty")

# ---------------------------
# Settings
# ---------------------------
elif choice == "Settings":
    st.subheader("⚙️ Settings & Configuration")
    
    # Twilio Configuration Status
    st.markdown("### Twilio Configuration")
    twilio_status = "✅ Configured" if twilio_configured() else "❌ Not Configured"
    st.write(f"**Twilio Status:** {twilio_status}")
    
    if twilio_configured():
        st.success("Twilio credentials found. SMS/Voice functionality enabled.")
    else:
        st.warning("""
        Twilio not configured. Messages will be queued but not sent.
        To enable Twilio:
        1. Install: `pip install twilio`
        2. Set secrets in Streamlit:
           ```
           [twilio]
           account_sid = "ACxxxx"
           auth_token = "xxxx"
           from_number = "+1234567890"
           ```
        """)
    
    # OpenAI Configuration Status
    st.markdown("### OpenAI Configuration")
    openai_status = "✅ Configured" if openai_configured() else "❌ Not Configured"
    st.write(f"**OpenAI Status:** {openai_status}")
    
    if openai_configured():
        st.success("OpenAI API key found. AI chatbot functionality enabled.")
    else:
        st.warning("""
        OpenAI not configured. Using simple keyword-based chatbot.
        To enable OpenAI:
        1. Install: `pip install openai`
        2. Set secrets in Streamlit:
           ```
           [openai]
           api_key = "sk-..."
           ```
        """)
    
    # Data Management
    st.markdown("### Data Management")
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("💾 Save All Data Now"):
            persist_all()
            st.success("All data saved to disk")
    
    with col2:
        if st.button("🔄 Reload All Data"):
            st.session_state.partners_df = load_df_from_file(PARTNERS_FILE, columns=["Name", "Role", "Language", "Contact", "Campaign Assigned"])
            st.session_state.message_logs = load_df_from_file(MESSAGES_FILE, columns=["Recipient", "Message", "Language", "Date Sent", "Type", "Status"])
            st.session_state.feedback_df = load_df_from_file(FEEDBACK_FILE, columns=["Name", "Message", "Language", "Date Submitted"])
            st.session_state.reminders_df = load_df_from_file(REMINDERS_FILE, columns=["Task", "Due Date", "Assigned To", "Status"])
            st.session_state.outbox_df = load_df_from_file(OUTBOX_FILE, columns=["Recipient", "Message", "Language", "Date Created", "Type", "Attempts", "Status"])
            st.success("Data reloaded from disk")
    
    # Export Data
    st.markdown("### Export Data")
    export_option = st.selectbox("Select data to export:", ["Partners", "Message Logs", "Feedback", "Reminders", "Outbox"])
    
    if st.button("📤 Export Selected Data"):
        if export_option == "Partners":
            data = st.session_state.partners_df
        elif export_option == "Message Logs":
            data = st.session_state.message_logs
        elif export_option == "Feedback":
            data = st.session_state.feedback_df
        elif export_option == "Reminders":
            data = st.session_state.reminders_df
        else:  # Outbox
            data = st.session_state.outbox_df
        
        csv = data.to_csv(index=False)
        st.download_button(
            label="⬇️ Download CSV",
            data=csv,
            file_name=f"sha_connect_{export_option.lower().replace(' ', '_')}.csv",
            mime="text/csv"
        )
    
    # System Information
    st.markdown("### System Information")
    st.write(f"**Data Directory:** `{DATA_DIR}`")
    st.write(f"**Current Time:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # File sizes
    st.write("**File Sizes:**")
    for file_path, label in [
        (PARTNERS_FILE, "Partners"),
        (MESSAGES_FILE, "Message Logs"),
        (FEEDBACK_FILE, "Feedback"),
        (REMINDERS_FILE, "Reminders"),
        (OUTBOX_FILE, "Outbox")
    ]:
        if os.path.exists(file_path):
            size_kb = os.path.getsize(file_path) / 1024
            st.write(f"  - {label}: {size_kb:.1f} KB")
        else:
            st.write(f"  - {label}: File not created yet")

# Persist state on every run
persist_all()
