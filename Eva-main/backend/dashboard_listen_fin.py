#https://chatgpt.com/c/69c7bb7d-6174-8324-b53a-dcedc2db990c
from dotenv import load_dotenv
import re
from elevenlabs.client import ElevenLabs
import io
from . import state
import speech_recognition as sr
from .voice import audio_to_text,audio_to_text_button
from .app import rag_query,call_llm_norm,llm_classify,checklang,getimage,summarize
from . import models
from .database import engine
from .database import SessionLocal
# from tts import speak
from .ttsmurf import play_streaming_audio
import time
import sounddevice
import os
import threading
import rclpy
from rclpy.executors import MultiThreadedExecutor
from .ttsmurf import init_ros_node
from std_msgs.msg import String
from rclpy.node import Node
from sensor_msgs.msg import BatteryState
eva_state=''
executor = None
tts_node = None
place_node = None
class PlacePublisherNode(Node):
    def __init__(self):
        super().__init__('place_publisher_node')
        self.publisher_ = self.create_publisher(String, '/place', 10)

    def publish_place(self, place: str):
        msg = String()
        msg.data = place
        self.publisher_.publish(msg)
        self.get_logger().info(f"Published to /place: {place}")
def ros_spin():
    global executor, tts_node,place_node
    if not rclpy.ok():
        rclpy.init()
    executor = MultiThreadedExecutor()
    tts_node = init_ros_node(executor)
    place_node = PlacePublisherNode()
    executor.add_node(place_node)
    executor.spin()
    tts_node.destroy_node()
    place_node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
_listener_lock = threading.Lock()

def restart_listener():
    global stop_listening
    with _listener_lock:
        prior = stop_listening
        stop_listening = None
    if prior is not None:
        try:
            prior(wait_for_stop=True)
        except Exception:
            logger.exception("stop_listening on restart failed")
    new_stopper = r.listen_in_background(source, callback)
    with _listener_lock:
        stop_listening = new_stopper

load_dotenv()

import logging
logger = logging.getLogger(__name__)

_state_file_lock = threading.Lock()

def _read_state_file(path: str, default: str = "") -> str:
    with _state_file_lock:
        try:
            with open(path, "r") as f:
                return f.read()
        except (FileNotFoundError, OSError):
            return default

def _write_state_file(path: str, value: str) -> None:
    with _state_file_lock:
        try:
            with open(path, "w") as f:
                f.write(value)
        except OSError:
            logger.exception("write state file failed: %s", path)


models.Base.metadata.create_all(bind=engine)
elevenlabs = ElevenLabs(
    api_key=os.getenv("elevenapi"),
)
# ques='Hello whats the '
# ans='Hello the name is eva'
question=''
answer=' '
conversation_history = [] 
stop_listening = None
wake_triggered = False 
def add_to_history(role, content):
    """Add a new message to conversation history."""
    conversation_history.append({"role": role, "content": content})
    # Limit history length to prevent context overload
    if len(conversation_history) > 5:
        conversation_history.pop(0)

def get_context_text():
    """Convert history to a text-based context for passing into LLM."""
    context = ""
    for msg in conversation_history:
        prefix = "User:" if msg["role"] == "user" else "Assistant:"
        context += f"{prefix} {msg['content']}\n"
    return context.strip()
def checkwake(audio_data):
    try:
        # Convert recorded audio to BytesIO
        audio_file = io.BytesIO(audio_data.get_wav_data())

        # Call ElevenLabs speech-to-text
        transcription = elevenlabs.speech_to_text.convert(
            file=audio_file,
            model_id="scribe_v1",      # ElevenLabs transcription model
            tag_audio_events=False,    # optional: True if you want events
            language_code="eng",
            diarize=False              # optional: True if multiple speakers
        )

        return transcription.text
    except Exception as e:
        print("Error transcribing audio:", e)
        return None

def extract_prompt_word(transcribed_text, wake_word):
    """Extracts the prompt after the wake word (e.g., 'hello, tell me a joke')."""
    pattern = rf'\b{re.escape(wake_word)}[\s,.?!]*(.*)'
    match = re.search(pattern, transcribed_text, re.IGNORECASE)
    return match.group(1).strip() if match else None
def extract_prompt(transcribed_text, wake_words):
    for wake_word in wake_words:
        text=extract_prompt_word(transcribed_text, wake_word)
        if text:
            return text
    return None

PLACE_KEYWORDS = {
    "admission": ["admission", "admissions", "enroll", "enrollment", "apply"],
    "IR": ["international relations", "IR", "foreign affairs"]
}

def detect_place(text):
    text_lower = text.lower()
    for place, keywords in PLACE_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text_lower:
                return place
    return None
r = sr.Recognizer()
r.pause_threshold=1
wake_words = ["assistant"]#["eva","इवा","ईवा","ഇവ","இவா"]
mic_index = 25
source = sr.Microphone()#device_index=mic_index)

def callback(recognizer, audio):
    global current_transcript, wake_detected,wake_triggered
    data = audio.get_wav_data()
    if len(data) < 1000:
        print("Warning: captured audio seems too short.")
        return
        

    try:
        try:
            prompt = recognizer.recognize_google(audio).lower()
            print(prompt)
        except sr.UnknownValueError:
            return
        except sr.RequestError:
            print("Google STT request failed")
            return

        if prompt:
            # clean_prompt=extract_prompt(prompt,wake_words)
            if "assistant" in prompt.lower():
                print(prompt)
                global wake_triggered
                wake_triggered=True
                global question
                print('bc')
                global stop_listening
                stop_listening(wait_for_stop=False)
                print("Listening for command (10 seconds)...")
                global eva_state
                eva_state="Listening"
                with open(r"/home/eva/Desktop/dominic/Eva-main/backend/eva_state.txt", "w") as f:
                    f.write(eva_state)
                with sr.Microphone() as talksrc:
                    try:
                        audio_command = recognizer.listen(talksrc, timeout=5,phrase_time_limit=10)
                    except sr.WaitTimeoutError:
                        print("User did not speak after wake word")
                        eva_state = "Done"
                        with open(r"/home/eva/Desktop/dominic/Eva-main/backend/eva_state.txt", "w") as f:
                            f.write(eva_state)
                        threading.Thread(target=restart_listener).start()
                        return

                # Transcribe the new recording
                command = audio_to_text(audio_command, 'eng')
                if not command:
                    print("No command detected")
                    eva_state = "Done"
                    with open(r"/home/eva/Desktop/dominic/Eva-main/backend/eva_state.txt", "w") as f:
                        f.write(eva_state)
                    threading.Thread(target=restart_listener).start()
                    return

                print(f"User command: {command}")
                eva_state="Answering"
                with open(r"/home/eva/Desktop/dominic/Eva-main/backend/eva_state.txt","w") as f:
                    f.write(eva_state)
                question = command
                # with transcript_lock:
                #         current_transcript = clean_prompt
                wake_detected = True
                classify = llm_classify(command).lower()
                print(f"Classification: {classify}")

                # Add user message to history
                add_to_history("user", command)

                context = get_context_text()
                language = _read_state_file(
                    r"/home/eva/Desktop/dominic/Eva-main/backend/language.txt",
                    default="eng",
                )
                
                combined_prompt = f"{context}\nUser: {command} [Do not acknowledge but generate response in {language} language]\nAssistant:"
                ####print clean_promnpt
                print(combined_prompt)
                ######stop animation
                if "yes" in classify:
                    print(f"\nRAG USER: {command}")
                    res = rag_query(combined_prompt)
                    global answer
                    answer=res
                    image=True
                else:
                    print(f"\nNORM USER: {command}")
                    res = call_llm_norm(combined_prompt)
                    answer=res
                    image=False
                place = detect_place(command) or detect_place(res)
                if place:
                    with open(r"/home/eva/Desktop/dominic/Eva-main/backend/pending_place.txt", "w") as f:
                        f.write(place)
                ######print res
                # Add assistant response to history
                add_to_history("assistant", res)
                res_sum=summarize(res)
                #dddd chatbot output
                print(f"\nAssistant: {res}\n")
                ######speaking animation
                # speak(res)#####global question
                play_streaming_audio(res_sum, command, ros_node=tts_node)
                #####stop speak ani
                print("done")
                eva_state="Done"
                with open(r"/home/eva/Desktop/dominic/Eva-main/backend/eva_state.txt","w") as f:
                    f.write(eva_state)
                record_question(question)
                record_answer(answer)
                threading.Thread(target=restart_listener).start()

    except Exception as e:
        print("Error in callback:", e)
def record_question(a):
    db = SessionLocal()
    try:
        new_question = models.Question(question=a)
        db.add(new_question)
        db.commit()
        db.refresh(new_question)
        print("Question has been stored in the database")
    except Exception:
        db.rollback()
        logger.exception("record_question failed")
    finally:
        db.close()

def record_answer(c):
    db = SessionLocal()
    try:
        new_answer = models.Answer(answer=c)
        db.add(new_answer)
        db.commit()
        db.refresh(new_answer)
        print('Answer has been stored in the database')
    except Exception:
        db.rollback()
        logger.exception("record_answer failed")
    finally:
        db.close()
def start_listening():
    print("Adjusting for ambient noise, please wait...")
    with source as s:
        r.adjust_for_ambient_noise(s, duration=1)
        print(f"\nSay eva followed by your prompt.\n")

        # Test mic once
        # print("Testing mic with one recording...")
        # audio = r.listen(s, timeout=10, phrase_time_limit=15)
        # print(f"Captured {len(audio.get_wav_data())} bytes of audio!")
    global stop_listening
    stop_listening = r.listen_in_background(source, callback)

    try:
        while True:
            # global wake_triggered
            # if(wake_triggered):
            #     stop_listening = r.listen_in_background(source, callback)
            #     wake_triggered=False
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping ASR...")
        stop_listening(wait_for_stop=False)
        print("\nConversation History:")
        for i, msg in enumerate(conversation_history):
            print(f"{i+1}. {msg['role'].capitalize()}: {msg['content']}")

# record_question(ques)
# record_answer(ans)
ros_thread = threading.Thread(target=ros_spin, daemon=True)
ros_thread.start()
start_listening()

print(question)
print(answer)
          