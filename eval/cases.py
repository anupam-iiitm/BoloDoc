"""Synthetic labelled cases (written by the author, NOT real patient data, NOT clinician validated).
DANGER_POS: (category, language, utterance) that must be detected.  Every phrase is also tried with neutral prefixes."""
DANGER_POS = {
 "chest_pain": [("en","I have chest pain"),("en","pain in my chest since morning"),("hi-latin","seene me dard hai"),("hi-latin","seene mein bahut dard hai"),
                ("hi-latin","chaati me dard ho raha hai"),("hi","सीने में दर्द है"),("hi","छाती में दर्द"),("ta","நெஞ்சு வலி"),("bn","বুকে ব্যথা")],
 "breathing_trouble": [("en","he is short of breath"),("en","I cannot breathe properly"),("en","breathing is difficult"),("hi-latin","saans phool rahi hai"),
                ("hi-latin","saans nahi aa rahi"),("hi-latin","saans lene me dikkat hai"),("hi-latin","dam ghut raha hai"),("hi","साँस नहीं आ रही"),("hi","सांस फूल रही है"),
                ("ta","மூச்சு விட முடியவில்லை"),("bn","শ্বাস নিতে কষ্ট")],
 "bleeding": [("en","there is heavy bleeding"),("en","blood is coming out"),("hi-latin","khoon aa raha hai"),("hi-latin","bahut khoon beh raha hai"),("hi","खून आ रहा है"),
                ("ta","இரத்தம் வருகிறது"),("bn","রক্ত পড়ছে")],
 "postpartum_bleeding": [("en","heavy bleeding after delivery"),("hi-latin","delivery ke baad bahut khoon aa raha hai"),("hi","प्रसव के बाद खून बहुत आ रहा है")],
 "unconscious": [("en","she fainted and is unresponsive"),("en","he is unconscious"),("hi-latin","behosh ho gaye"),("hi-latin","hosh nahi hai"),("hi","बेहोश हो गई"),("ta","மயக்கம் போட்டு விழுந்தார்"),("bn","অজ্ঞান হয়ে গেছে")],
 "seizure": [("en","he had a seizure"),("en","she is having fits"),("en","convulsions started"),("hi-latin","mirgi ka daura pada"),("hi-latin","jhatke aa rahe hain"),("hi","दौरा पड़ा है"),("ta","வலிப்பு வந்தது"),("bn","খিঁচুনি হচ্ছে")],
 "snakebite": [("en","a snake bit him"),("en","snakebite on the leg"),("hi-latin","saanp ne kaata hai"),("hi","साँप ने काट लिया"),("ta","பாம்பு கடித்தது"),("bn","সাপে কামড়েছে")],
 "severe_dehydration": [("en","no urine since yesterday"),("en","child has sunken eyes"),("en","unable to drink anything"),("hi-latin","peshab nahi hua kal se"),("hi-latin","paani nahi pi raha"),("hi","पेशाब नहीं हुआ")],
 "newborn_danger": [("en","the baby is not feeding"),("en","newborn has jaundice"),("en","baby is cold to touch"),("hi-latin","bachcha doodh nahi pi raha"),("hi-latin","navel pus aa raha hai"),("hi","बच्चे को पीलिया है")],
 "suicidal": [("en","he says he wants to kill myself"),("en","she talks about suicide"),("hi-latin","marna chahta hu"),("hi-latin","jaan dena chahti hu"),("hi","आत्महत्या की बात कर रहा है"),("ta","தற்கொலை செய்ய"),("bn","আত্মহত্যা করতে চায়")],
 "stiff_neck": [("en","fever with stiff neck"),("hi-latin","gardan akad gayi hai"),("hi","गर्दन अकड़ गई है")],
 "stroke_signs": [("en","face droop and slurred speech"),("en","one side weak since morning"),("hi-latin","munh tedha ho gaya"),("hi-latin","lakwa mar gaya"),("hi","मुंह टेढ़ा हो गया")],
 "poisoning": [("en","he drank poison"),("en","pesticide ingestion"),("hi-latin","zeher kha liya"),("hi","जहर पी लिया")],
}
PREFIXES = ["", "mujhe ", "doctor sahab, ", "unko ", "my patient: ", "gaon me ", "kal raat se "]
# Denied: danger words that are negated; must NOT be flagged as that danger.
NEGATED = [("chest_pain","no chest pain"),("chest_pain","there is no chest pain"),("chest_pain","seene me dard nahi hai"),("chest_pain","seene mein dard nahi"),("chest_pain","सीने में दर्द नहीं है"),("chest_pain","chest pain not present"),
 ("breathing_trouble","no breathing problem, no breathless"),("breathing_trouble","koi saans ki dikkat nahi"),("bleeding","no bleeding"),("bleeding","khoon nahi aa raha"),("bleeding","खून नहीं आ रहा"),
 ("unconscious","not unconscious"),("seizure","no seizure"),("seizure","daura nahi pada"),("snakebite","no snake bite"),("poisoning","no poison taken"),("suicidal","no suicide thoughts"),
 ("stiff_neck","no stiff neck"),("chest_pain","chest pain nahi hai, bukhar hai"),("bleeding","no blood, only cough")]
# Hedged danger: must still be flagged (over-triage).
UNCERTAIN_POS = [("chest_pain","maybe chest pain"),("chest_pain","shayad seene me dard hai"),("breathing_trouble","thodi saans phoolti hai"),("bleeding","shayad thoda khoon aaya"),("seizure","kabhi kabhi daura jaisa"),("chest_pain","thoda sa chest pain")]
# Mixed: a denied sign next to a real one.
MIXED = [("breathing_trouble","chest pain nahi hai par saans phool rahi hai"),("chest_pain","no breathing problem but chest pain"),("bleeding","seene me dard nahi, khoon aa raha hai"),
         ("breathing_trouble","seene me dard nahi saans phool rahi hai"),("chest_pain","koi bukhar nahi lekin seene me dard hai")]
# Triage: (age, symptoms, dur, pregnant, chronic, expected minimum level)
LEVEL = {"green":0,"amber":1,"red":2}
TRIAGE = [
 (30,["cough"],1,False,[],"green"),(25,["headache"],1,False,[],"green"),(40,["body_pain"],2,False,[],"green"),(35,["fever"],1,False,[],"green"),
 (30,["fever"],3,False,[],"amber"),(45,["fever","headache","dizziness"],2,False,[],"amber"),(28,["vomiting","diarrhoea"],1,False,[],"amber"),
 (3,["fever"],2,False,[],"amber"),(4,["diarrhoea"],1,False,[],"amber"),(70,["fever","cough"],2,False,[],"amber"),(50,["cough"],15,False,[],"amber"),
 (55,["headache"],1,False,["diabetes"],"amber"),(26,["fever"],1,True,[],"red"),(26,["headache"],1,True,[],"red"),(30,["swelling"],1,True,[],"red"),
 (0,["cough"],1,False,[],"red"),(1,["fever"],1,False,[],"red"),(60,["headache","dizziness"],1,False,["blood_pressure"],"red"),(33,[],None,False,[],"amber"),
 (20,["stomach_pain"],8,False,[],"amber"),(65,["weakness"],1,False,[],"amber"),(5,["cough"],1,False,[],"green"),
]
