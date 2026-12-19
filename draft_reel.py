"""Draft reel generator — script/visuals local, Gemini sirf voice (TTS) ke liye.

Instagram par post nahi hota. Ye script fixed topic/script use karta hai,
isliye Gemini script/image generation ki zarurat nahi. Sirf TTS call Gemini se
jaati hai. Output: draft.mp4
"""

import ig_bot as bot

THEME_NAME = "midnight"

# kind, speech, sticker, image, layout
SCRIPT = [
    ("hook", "Jab andar ka kuch bhaari ho jaaye, to sabr kya kehta hai?",
     "st_serious.png", "images/sabr-shukr-sukoon_1.jpg", "A"),
    ("story", "Sabr matlab bas bese na bolna nahi; yeh wo qeemat hai jo mushkil ke beech mein tumhe sambhal rahi hai.",
     "st_neutral.png", "images/desert-dawn-calm_1.jpg", "B"),
    ("story", "Sabr ke saath shukr aata hai; jo tumhare paas hai uska ehsaas karna, mushkil mein bhi dil ko halka karta hai.",
     "st_happy.png", "images/garden-flowers-courtyard_1.jpg", "A"),
    ("story", "Jab dil thak jaaye, ek chhoti dua aur ek saans mein wapas aana hi sabr ka shuru hota hai.",
     "st_explain.png", "images/tasbeeh-wood-cloth_1.jpg", "B"),
    ("story", "Aaj ka ek chhota qadam — kal ke liye thoda sa aada bana deta hai.",
     "st_book.png", "images/book-light-knowledge_1.jpg", "A"),
    ("cta", "Daily Islamic reminders ke liye follow karein",
     "st_explain.png", None, None),
]


def main():
    bot.set_theme(THEME_NAME)
    scenes = [
        {"kind": kind, "speech": speech, "sticker": sticker,
         "image": image, "layout": layout}
        for kind, speech, sticker, image, layout in SCRIPT
    ]
    style = {"pattern": "stars", "glow_y": 120, "particles": "both", "seed": 7}
    print("Draft ban raha hai — script fixed, sirf voice Gemini se.")
    bot.build_reel(scenes, 1, style, out="draft.mp4")
    print("Draft ready: draft.mp4")


if __name__ == "__main__":
    main()