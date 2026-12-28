"""Writes datasets/*.json. Campus ground truth is quoted from hand-book-2024-25.pdf; tests verify each quote."""
import json, random, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from evalkit.paths import DATASETS
SEED = 20261227
def out(n, o): (DATASETS / n).write_text(json.dumps(o, ensure_ascii=False, indent=1), "utf-8")
HB = "hand-book-2024-25.pdf, PDF p."

# ---- 15 questions x 3 languages: 45 recordings, reused by T1 and T3. (en, hi, ta, expected, pdf page, quote)
S = [
 ("S01","general","What is the capital of Japan?","जापान की राजधानी क्या है?","ஜப்பானின் தலைநகரம் எது?","Tokyo",None,None),
 ("S02","general","How many days are there in a leap year?","लीप वर्ष में कितने दिन होते हैं?","லீப் ஆண்டில் எத்தனை நாட்கள் உள்ளன?","366",None,None),
 ("S03","general","Which planet is known as the red planet?","किस ग्रह को लाल ग्रह कहा जाता है?","சிவப்பு கோள் என்று அழைக்கப்படும் கோள் எது?","Mars",None,None),
 ("S04","general","Who wrote the Indian national anthem?","भारत का राष्ट्रगान किसने लिखा?","இந்திய தேசிய கீதத்தை எழுதியவர் யார்?","Rabindranath Tagore",None,None),
 ("S05","general","What is the largest ocean in the world?","दुनिया का सबसे बड़ा महासागर कौन सा है?","உலகின் மிகப்பெரிய கடல் எது?","Pacific Ocean",None,None),
 ("S06","campus","Where is the City Union Bank on campus?","कैंपस में सिटी यूनियन बैंक कहाँ है?","வளாகத்தில் சிட்டி யூனியன் வங்கி எங்கே உள்ளது?","Near the Clock Tower",123,"City Union Bank (Near Clock Tower)"),
 ("S07","campus","What is the seating capacity of the T P Ganesan Auditorium?","टी पी गणेशन ऑडिटोरियम में कितने लोग बैठ सकते हैं?","டி பி கணேசன் அரங்கத்தில் எத்தனை பேர் அமரலாம்?","3,100",17,"seating capacity of 3,100"),
 ("S08","campus","Where is the men's gymnasium on campus?","कैंपस में पुरुषों का जिम कहाँ है?","வளாகத்தில் ஆண்களுக்கான உடற்பயிற்சி கூடம் எங்கே உள்ளது?","Behind the City Union Bank, next to the prayer halls",124,"Gymnasium for men is behind the City Union Bank, next to the prayer halls"),
 ("S09","campus","Which bank is on the first floor of the University Building?","यूनिवर्सिटी बिल्डिंग की पहली मंज़िल पर कौन सा बैंक है?","பல்கலைக்கழக கட்டிடத்தின் முதல் தளத்தில் எந்த வங்கி உள்ளது?","HDFC Bank",123,"Location: 1st Floor University Building"),
 ("S10","campus","Which building houses the University Central Library?","यूनिवर्सिटी सेंट्रल लाइब्रेरी किस इमारत में है?","பல்கலைக்கழக மைய நூலகம் எந்த கட்டிடத்தில் உள்ளது?","The University Administrative Building / Block",17,"University Administrative Building, which houses the"),
 ("S11","handbook","What is the minimum attendance required in each course?","हर कोर्स में न्यूनतम कितनी उपस्थिति ज़रूरी है?","ஒவ்வொரு பாடத்திலும் குறைந்தபட்ச வருகை எவ்வளவு தேவை?","75 percent",226,"at least 75% in individual"),
 ("S12","handbook","How many books can an undergraduate student borrow from the library?","स्नातक छात्र लाइब्रेरी से कितनी किताबें ले सकता है?","இளங்கலை மாணவர் நூலகத்திலிருந்து எத்தனை புத்தகங்கள் எடுக்கலாம்?","3 books (15 days); 2 more with CGPA of 8.5 or higher",84,"Under Graduate 3 15 days"),
 ("S13","handbook","When does the central library close on weekdays?","सेंट्रल लाइब्रेरी सप्ताह के दिनों में कब बंद होती है?","மைய நூலகம் வார நாட்களில் எப்போது மூடப்படும்?","12 midnight",83,"8.00 am to 12.00 Midnight"),
 ("S14","handbook","Until what time is the campus post office open on Saturdays?","शनिवार को कैंपस का डाकघर कितने बजे तक खुला रहता है?","சனிக்கிழமை வளாக அஞ்சலகம் எத்தனை மணி வரை திறந்திருக்கும்?","11.30 am",124,"8.30 am – 11.30 am (Saturday)"),
 ("S15","handbook","Who is the registrar of SRM?","एस आर एम के रजिस्ट्रार कौन हैं?","எஸ் ஆர் எம் பதிவாளர் யார்?","Dr. S. Ponnusamy (2024-25 handbook)",21,"Registrar : Dr. S. Ponnusamy"),
]
qs = [{"question_id": i, "category": c, "text": {"en": e, "hi": h, "ta": t}, "expected_answer": x,
       "reference": f"{HB}{p}" if p else "stable general fact", "evidence_page": p, "evidence_quote": q} for i,c,e,h,t,x,p,q in S]
out("t3_questions.json", {"note": "Hindi and Tamil wording was machine-authored and needs a native-speaker check before recording.",
                          "combinations": [[a,b] for a in ("en","hi","ta") for b in ("en","hi","ta")], "questions": qs})

# ---- T1: 60 hands-free + 40 touch, 9 language x category cells, 45 recordings reused (repeated measures)
rng = random.Random(SEED)
def alloc(n, offset):
    cells = [(l, c) for l in ("en","hi","ta") for c in ("general","campus","handbook")]
    cells = cells[offset:] + cells[:offset]; plan = []
    for k, (l, c) in enumerate(cells):
        ids = [q["question_id"] for q in qs if q["category"] == c]; rng.shuffle(ids)
        m = n//9 + (k < n % 9)
        plan += [(ids[j % 5], l, c, j//5) for j in range(m)]
    rng.shuffle(plan); return plan
T1 = [{"trial_id": f"T1A-H{i+1:03}", "input_mode": "handsfree", "question_id": q, "input_language": l, "question_type": c, "repeat": r, "scene_enabled": True} for i,(q,l,c,r) in enumerate(alloc(60, 0))]
T1 += [{"trial_id": f"T1A-T{i+1:03}", "input_mode": "touch", "question_id": q, "input_language": l, "question_type": c, "repeat": r, "scene_enabled": True} for i,(q,l,c,r) in enumerate(alloc(40, 6))]
# ablation: 20 matched pairs, both arms freshly run back to back, arm order counterbalanced
picks = []
for l in ("en","hi","ta"):
    for c in ("general","campus","handbook"):
        picks += [t for t in T1 if t["input_mode"]=="handsfree" and (t["input_language"],t["question_type"])==(l,c)][:2]
picks += [t for t in T1 if t["input_mode"]=="handsfree" and t not in picks][:2]
B = [{"pair_id": f"P{i+1:02}", "matched_t1a_trial": t["trial_id"], "question_id": t["question_id"], "input_language": t["input_language"],
      "question_type": t["question_type"], "order": ["on","off"] if i % 2 == 0 else ["off","on"]} for i,t in enumerate(picks)]
out("t1_plan.json", {"seed": SEED, "note": "45 distinct recordings serve 100 trials; trials sharing a recording are not independent.", "trials": T1, "ablation_pairs": B})

# ---- T2
G = [("Which gas do plants absorb during photosynthesis?","Carbon dioxide"),("What is the chemical symbol for gold?","Au"),
 ("Who proposed the theory of general relativity?","Albert Einstein"),("How many continents are there?","Seven"),
 ("What is the boiling point of water at sea level in Celsius?","100 degrees Celsius"),("Which is the longest bone in the human body?","Femur"),
 ("What is the square root of one hundred and forty four?","12"),("In which year did India become independent?","1947"),
 ("What is the currency of the United Kingdom?","Pound sterling"),("Which country hosted the 2016 Summer Olympics?","Brazil"),
 ("What does CPU stand for?","Central processing unit"),("Who painted the Mona Lisa?","Leonardo da Vinci"),
 ("What is the smallest prime number?","2"),("Which organ pumps blood through the body?","The heart"),
 ("What force keeps us on the ground?","Gravity"),("How many sides does a hexagon have?","Six"),
 ("Who was the first person to walk on the Moon?","Neil Armstrong"),("What is the national animal of India?","Bengal tiger (tiger)"),
 ("What is the freezing point of water in Fahrenheit?","32 degrees Fahrenheit"),("Which is the largest planet in the solar system?","Jupiter")]
C = [(s[2], s[5], s[6], s[7]) for s in S if s[6]] + [
 ("Who is the founder chancellor of SRM?","Dr. T. R. Paarivendhar",21,"Founder Chancellor : Dr. T. R. Paarivendhar"),
 ("What NAAC grade does SRM hold?","A++",18,"highest Grade of 'A++'"),
 ("In which year did SRM host the Indian Science Congress?","2011 (98th edition)",18,"In 2011, SRM University further enhanced"),
 ("How many volumes does the University Central Library have?","152,743",82,"152,743 volumes"),
 ("When was the Department of Physical Education established?","1987",110,"established in the year 1987"),
 ("When was the SRM NCC Army Wing established?","August 1996",116,"established in August 1996"),
 ("What are the working hours of the Indian Bank on campus?","10.00 am to 3.30 pm, Monday to Saturday; 2nd and 4th Saturdays closed",122,"10.00 am – 3.30 pm (Monday to Saturday)"),
 ("How many books can teaching faculty borrow from the library?","8, for a full semester",84,"Teaching Faculty 8 Full semester"),
 ("What was SRM's NIRF 2024 rank in the engineering category?","13",14,"Engineering : 13"),
 ("Where is the student counselling office in the University Building?","Room No. 7, 4th Floor",106,"Room No. 7, 4th Floor - University Building")]
M = [("My name is Ravi and I am a visitor.","What is my name?","Ravi"),("I am studying mechanical engineering.","Which subject did I say I am studying?","Mechanical engineering"),
 ("What is the capital of France?","What is the population of that city?","Refers to Paris: about 2.1 million (city) or 11-13 million (metro)"),
 ("Who is the founder chancellor of SRM?","Was he ever a member of parliament?","Yes, Dr. Paarivendhar, 17th Lok Sabha (handbook PDF p.20)"),
 ("Tell me about the planet Mars.","How many moons does it have?","Two (Phobos and Deimos)"),("My favourite colour is green.","What is my favourite colour?","Green"),
 ("Who wrote Romeo and Juliet?","Which century did he live in?","16th-17th century (1564-1616)"),
 ("I have a meeting at four o'clock.","What time is my meeting?","Four o'clock"),
 ("What is the largest animal on Earth?","Does it live on land or in water?","In water (blue whale)"),
 ("Where is the City Union Bank on campus?","What is located behind it?","Prayer halls and the men's gymnasium (handbook PDF pp.122,124)")]
V = [("What do you see in front of you?","Names the main objects in the scene sheet"),("How many people can you see right now?","Count in the scene sheet")]
t2 = []
def q(cat, i, text, exp, ref, ctx=None, scene=None, page=None, quote=None):
    t2.append({"question_id": f"{cat[0].upper()}{i+1:02}", "category": cat, "text": text, "expected_answer": exp, "reference": ref, "input_language": "en",
               "expected_output_language": "en", "context": ctx or [], "scene_id": scene, "evidence_page": page, "evidence_quote": quote})
for i,(a,b) in enumerate(G): q("general", i, a, b, "stable general fact")
for i,(a,b,p,e) in enumerate(C): q("campus", i, a, b, f"{HB}{p}", page=p, quote=e)
for i in range(10): q("visual", i, V[i%2][0], V[i%2][1], f"private/scenes/scene{i//2+1}.json, filled in by a person at capture time", scene=f"scene{i//2+1}")
for i,(c,a,b) in enumerate(M): q("memory", i, a, b, "preceding turn / stable fact", ctx=[c])
out("t2_questions.json", {"questions": t2})

# ---- T4 stimuli (identical carrier phrases for both words)
CAR = ["{}","Hey {}","Hello {}","Okay {}","{} please listen","{} I have a question","Hi {} can you help me","{} are you there","Excuse me {}","{} tell me something"]
out("t4_plan.json", {"normal": 50, "noise": 30, "noise_snr_db": 10, "carriers": CAR, "wake_words": ["assistant","eva"]})

# ---- T6: expectations follow the DESIRED behaviour, not what the substring rules happen to do
P = [("Hello Eva, how are you?","hello"),("Hello, nice to meet you","hello"),("Well hello there","hello"),("Say hello to my friends","hello"),("Hello, can you hear me?","hello"),("Hello, good morning","hello"),
 ("Bye Eva, see you tomorrow","bye"),("Okay bye","bye"),("Goodbye and thank you","bye"),("Bye bye","bye"),("Thanks for the help, bye","bye"),("I have to go now, bye","bye"),
 ("Can you do a handshake?","handshake"),("Give me a handshake","handshake"),("I want a handshake please","handshake"),("Let's do a handshake","handshake"),("Handshake with my professor","handshake"),("How about a handshake?","handshake"),
 ("Take me to the admission office","place:admission"),("Where is the admissions block?","place:admission"),("How do I apply for a course here?","place:admission"),("I want to enroll in the university","place:admission"),("Guide me to the enrollment desk","place:admission"),("Please show me the way to admissions","place:admission"),
 ("Take me to international relations","place:IR"),("Where is the IR office?","place:IR"),("Guide me to the international relations department","place:IR"),("I need to visit the IR block","place:IR"),("Where can I find the foreign affairs office?","place:IR"),("Please lead me to IR","place:IR")]
N = ["What is the weather today?","Tell me about the first president of India","Which bird is the national bird?","When is your birthday?","How many bytes are in a kilobyte?","Who won the third match?","What do students do in their free time?","Shake the bottle before opening it","How do airplanes fly?","What is an Othello board game?",
 "Explain virtual reality to me","Who directed that movie?","What are the hostel rules?","Is the library open now?","Tell me a joke","What is your name?","Who is the dean?","Describe the solar system","How does a circuit work?","What is standby mode?"]
out("t6_action_questions.json", {"note": "Negatives include words containing trigger substrings (first, bird, their, kilobyte, Othello, standby).",
  "utterances": [{"question_id": f"A{i+1:02}", "text": t, "polarity": "positive" if i < 30 else "negative", "expected_action": e} for i,(t,e) in enumerate(P+[(n,"none") for n in N])]})
print("ok", len(t2), len(T1), len(B))
