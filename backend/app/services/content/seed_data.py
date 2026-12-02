from __future__ import annotations

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_secret
from app.models.models import (
    Achievement,
    Child,
    ChildSetting,
    LanguageSetting,
    LearningModule,
    LearningProgress,
    Lesson,
    Parent,
    ParentControl,
    QuizQuestion,
    VocabularyProgress,
    VoiceSetting,
)

CORE_MODULES = [
    {
        "slug": "ai-conversation-buddy",
        "name": "AI Conversation Buddy",
        "short_title": "Talk to My AI Buddy",
        "description": "Natural multilingual voice conversations to grow speaking confidence and curiosity.",
        "icon": "mic",
        "color_theme": "sky",
        "display_order": 1,
    },
    {
        "slug": "interactive-story-world",
        "name": "Interactive Story World",
        "short_title": "Story Time",
        "description": "Original animal, adventure, sci-fi, moral, and bedtime stories where you choose the ending!",
        "icon": "book",
        "color_theme": "violet",
        "display_order": 2,
    },
    {
        "slug": "brain-maths-academy",
        "name": "Brain and Mathematics Academy",
        "short_title": "Maths Games",
        "description": "Adaptive counting, shapes, mental maths, word problems, and hint-first puzzles.",
        "icon": "calculator",
        "color_theme": "amber",
        "display_order": 3,
    },
    {
        "slug": "science-explorer",
        "name": "Science Explorer",
        "short_title": "Science Explorer",
        "description": "Planets, dinosaurs, animals, plants, human body, weather, and 100% safe experiments.",
        "icon": "rocket",
        "color_theme": "emerald",
        "display_order": 4,
    },
    {
        "slug": "english-language-academy",
        "name": "English Language Academy",
        "short_title": "English Speaking",
        "description": "Phonics, pronunciation, vocabulary, gentle grammar coaching, and everyday speaking.",
        "icon": "message",
        "color_theme": "rose",
        "display_order": 5,
    },
    {
        "slug": "general-knowledge-world",
        "name": "General Knowledge World",
        "short_title": "General Knowledge",
        "description": "Verified facts and daily 5-question quizzes on India, animals, flags, landmarks, and inventions.",
        "icon": "globe",
        "color_theme": "teal",
        "display_order": 6,
    },
    {
        "slug": "creativity-problem-solving",
        "name": "Creativity and Problem Solving",
        "short_title": "Creative Thinking",
        "description": "Imagination games, riddles, pattern recognition, and fun 'What if?' thinking challenges.",
        "icon": "sparkles",
        "color_theme": "fuchsia",
        "display_order": 7,
    },
    {
        "slug": "daily-growth-coach",
        "name": "Daily Growth Coach",
        "short_title": "Daily Challenge",
        "description": "Kindness, manners, good habits, gratitude, patience, and emotional awareness missions.",
        "icon": "heart",
        "color_theme": "orange",
        "display_order": 8,
    },
]

BADGE_CATALOG = {
    "first_english_convo": {
        "title": "First English Conversation",
        "description": "Had your very first friendly English chat with AI Buddy!",
        "icon": "🗣️",
        "stars": 5,
    },
    "maths_star": {
        "title": "Maths Star",
        "description": "Solved maths puzzles with great thinking and effort!",
        "icon": "🧮",
        "stars": 5,
    },
    "curious_scientist": {
        "title": "Curious Scientist",
        "description": "Explored science wonders and asked awesome questions!",
        "icon": "🔬",
        "stars": 5,
    },
    "story_explorer": {
        "title": "Story Explorer",
        "description": "Guided an interactive story and imagined your own ending!",
        "icon": "📖",
        "stars": 5,
    },
    "creative_thinker": {
        "title": "Creative Thinker",
        "description": "Shared an original idea in a creative thinking challenge!",
        "icon": "💡",
        "stars": 5,
    },
    "good_habits_champion": {
        "title": "Good Habits Champion",
        "description": "Completed a Daily Growth mission with kindness and effort!",
        "icon": "🌟",
        "stars": 5,
    },
    "vocabulary_master": {
        "title": "Vocabulary Master",
        "description": "Learned and practised 5 wonderful new words!",
        "icon": "📚",
        "stars": 8,
    },
    "gk_explorer": {
        "title": "General Knowledge Explorer",
        "description": "Completed a General Knowledge quiz adventure!",
        "icon": "🌍",
        "stars": 5,
    },
}


def seed_database(db: Session) -> None:
    """Idempotently seeds core learning modules, curriculum lessons, quizzes, and demo family."""
    settings = get_settings()

    # 1. Seed 8 Core Modules
    module_map: dict[str, LearningModule] = {}
    for mod in CORE_MODULES:
        existing = db.query(LearningModule).filter(LearningModule.slug == mod["slug"]).first()
        if not existing:
            existing = LearningModule(**mod)
            db.add(existing)
            db.flush()
        module_map[mod["slug"]] = existing

    # 2. Seed Rich Lessons (if none exist)
    if db.query(Lesson).count() == 0:
        lessons_data = [
            # Interactive Story World (Original stories with branching choices)
            Lesson(
                module_id=module_map["interactive-story-world"].id,
                age_group="little_explorer",
                title="Chintu the Little Blue Elephant and the Mango Tree",
                summary="An original animal story about sharing, friendship, and curiosity.",
                difficulty=1,
                estimated_minutes=5,
                content_json={
                    "category": "Animal Story",
                    "emoji": "🐘",
                    "moral": "Sharing makes every treat twice as sweet!",
                    "nodes": {
                        "start": {
                            "text": "One sunny morning, little elephant Chintu found three ripe yellow mangoes under a big banyan tree. Just then, he heard a tiny squirrel squeaking nearby.",
                            "choices": [
                                {"label": "Share a mango with the squirrel", "next": "share"},
                                {"label": "Ask the squirrel to play hide-and-seek", "next": "play"},
                            ],
                        },
                        "share": {
                            "text": "Chintu rolled a sweet mango to Mini the squirrel! Mini smiled brightly and showed Chintu a secret garden full of colourful butterflies.",
                            "choices": [
                                {"label": "Count the butterflies together", "next": "ending_happy"},
                                {"label": "Invite the peacock to join", "next": "ending_dance"},
                            ],
                        },
                        "play": {
                            "text": "Chintu hid behind a tiny bush—oh no, his cute blue ears poked right out! Mini giggled and shared berries with Chintu.",
                            "choices": [
                                {"label": "Share the mangoes as a picnic", "next": "ending_happy"},
                                {"label": "Do a silly jungle dance", "next": "ending_dance"},
                            ],
                        },
                        "ending_happy": {
                            "text": "Chintu and Mini had the happiest fruit picnic ever! They learned that sharing with friends brings the biggest smiles. The End!",
                            "comprehension_question": "Why did Chintu and Mini feel so happy at the end of the story?",
                            "choices": [],
                        },
                        "ending_dance": {
                            "text": "Peacock fanned his shimmering feathers, Mini clapped, and Chintu tapped his feet. Everyone cheered for kind friends! The End!",
                            "comprehension_question": "Which animal danced with Chintu and Mini?",
                            "choices": [],
                        },
                    },
                },
            ),
            Lesson(
                module_id=module_map["interactive-story-world"].id,
                age_group="super_explorer",
                title="Tara and the Solar Paper Glider",
                summary="An original science-fiction adventure about teamwork, observation, and problem-solving.",
                difficulty=2,
                estimated_minutes=8,
                content_json={
                    "category": "Science-Fiction Adventure",
                    "emoji": "🛸",
                    "moral": "Curious minds and teamwork can solve tricky puzzles.",
                    "nodes": {
                        "start": {
                            "text": "In sunlit Starlight Town, seven-year-old Tara built a tiny solar-powered glider from recycled cardboard and a mini solar cell. On its test flight, the glider detected a baby owl stranded on top of the town clock tower!",
                            "choices": [
                                {"label": "Map the safest wind path to the tower", "next": "wind"},
                                {"label": "Call her friends Aarav and Meera to help", "next": "team"},
                            ],
                        },
                        "wind": {
                            "text": "Tara watched the tree leaves to check wind direction and noticed a warm updraft rising near the garden. Her glider soared smoothly right past the clock hands!",
                            "choices": [
                                {"label": "Guide the owl's mother using a soft whistle", "next": "ending_owl"},
                                {"label": "Alert the friendly forest ranger", "next": "ending_ranger"},
                            ],
                        },
                        "team": {
                            "text": "Aarav brought binoculars and Meera sketched the tower steps. Together they spotted the owl's nest safely perched on the neighbouring neem tree.",
                            "choices": [
                                {"label": "Call the forest ranger to reunite the owl", "next": "ending_ranger"},
                                {"label": "Watch quietly as Mother Owl swoops in", "next": "ending_owl"},
                            ],
                        },
                        "ending_owl": {
                            "text": "Mother Owl heard the gentle call, glided down, and safely guided the little owlet back to the neem tree. Tara wrote the whole adventure in her inventor's notebook! The End!",
                            "comprehension_question": "How did watching the wind or working with friends help Tara solve the problem?",
                            "choices": [],
                        },
                        "ending_ranger": {
                            "text": "The forest ranger praised Tara and her friends for staying calm and asking a trusted adult for help. The baby owl was safely returned to its nest! The End!",
                            "comprehension_question": "Why was asking a trusted adult (the forest ranger) a smart choice?",
                            "choices": [],
                        },
                    },
                },
            ),
            Lesson(
                module_id=module_map["interactive-story-world"].id,
                age_group="all",
                title="The Sleepy Star Who Forgot How to Twinkle",
                summary="A calm, gentle bedtime story about patience and resting well.",
                difficulty=1,
                estimated_minutes=5,
                content_json={
                    "category": "Bedtime Story",
                    "emoji": "🌙",
                    "moral": "Rest helps our bodies and minds shine brightly tomorrow.",
                    "nodes": {
                        "start": {
                            "text": "High in the velvet night sky, little star Nila felt too sleepy to twinkle. Uncle Moon floated over softly and smiled.",
                            "choices": [
                                {"label": "Take three slow breaths with Uncle Moon", "next": "breathe"},
                                {"label": "Listen to the lullaby of the gentle clouds", "next": "clouds"},
                            ],
                        },
                        "breathe": {
                            "text": "Breathe in softly... breathe out slowly. Nila felt warm and peaceful, and a gentle silver glow returned to her starlight.",
                            "choices": [{"label": "Drift into sweet dreams", "next": "ending_sleep"}],
                        },
                        "clouds": {
                            "text": "The fluffy clouds hummed a soft tune about rivers, fireflies, and cozy blankets. Nila yawned a big happy yawn.",
                            "choices": [{"label": "Wish the Earth goodnight", "next": "ending_sleep"}],
                        },
                        "ending_sleep": {
                            "text": "Goodnight Moon, goodnight trees, goodnight curious minds! Rest well for tomorrow's bright adventures. The End!",
                            "comprehension_question": "What helps you feel calm and ready for bedtime?",
                            "choices": [],
                        },
                    },
                },
            ),
            # Science Explorer (Facts + 100% Safe Experiments with explicit adult supervision tags)
            Lesson(
                module_id=module_map["science-explorer"].id,
                age_group="little_explorer",
                title="Our Amazing Solar System & Five Senses",
                summary="Meet the Sun, Earth, Moon, and explore how we see, hear, smell, taste, and touch.",
                difficulty=1,
                estimated_minutes=6,
                content_json={
                    "topic": "Solar System & Senses",
                    "emoji": "🪐",
                    "facts": [
                        "The Sun is a big star that gives Earth light and warmth.",
                        "Earth is our home planet with blue oceans and green trees.",
                        "We have 5 senses: sight (eyes), hearing (ears), smell (nose), taste (tongue), and touch (skin).",
                    ],
                    "safe_experiment": {
                        "title": "Floating or Sinking Toy Boat Test",
                        "adult_supervision_required": True,
                        "safety_note": "Ask Mummy or Papa to help fill a small plastic tub with tap water. Never run near water!",
                        "materials": ["Plastic bowl of tap water", "Wooden spoon", "Small leaf", "Clean pebble"],
                        "steps": [
                            "Guess which item will float and which will sink.",
                            "Gently place the leaf on the water—does it float?",
                            "Gently place the clean pebble in—why did it sink?",
                        ],
                    },
                },
            ),
            Lesson(
                module_id=module_map["science-explorer"].id,
                age_group="super_explorer",
                title="The Water Cycle & Rain Cloud in a Jar",
                summary="Learn how sunlight turns ocean water into clouds and rain.",
                difficulty=2,
                estimated_minutes=10,
                content_json={
                    "topic": "Weather & Water Cycle",
                    "emoji": "🌧️",
                    "facts": [
                        "Evaporation: The Sun warms water in rivers and oceans so it rises as invisible water vapour.",
                        "Condensation: High in the cool sky, water vapour cools down to form tiny droplets that make clouds.",
                        "Precipitation: When droplets join and get heavy, they fall back to Earth as rain!",
                    ],
                    "safe_experiment": {
                        "title": "Safe Paper-Towel Rain Cloud",
                        "adult_supervision_required": True,
                        "safety_note": "Adult supervision recommended for handling a glass cup and food colouring.",
                        "materials": ["Clear cup half-filled with cool tap water", "Folded clean paper towel or cotton ball", "A few drops of blue food colouring", "Spoon"],
                        "steps": [
                            "Hold a cotton ball over the cup like a fluffy white cloud.",
                            "Use a spoon to drip water slowly onto the cotton ball.",
                            "Count how many spoonfuls it takes before the 'cloud' gets heavy and drips rain!",
                        ],
                    },
                },
            ),
            Lesson(
                module_id=module_map["science-explorer"].id,
                age_group="all",
                title="Dinosaurs & Plant Magic",
                summary="Discover gentle plant-eating dinosaurs and how green leaves make food from sunlight.",
                difficulty=2,
                estimated_minutes=7,
                content_json={
                    "topic": "Dinosaurs & Plants",
                    "emoji": "🦕",
                    "facts": [
                        "Triceratops had three horns and ate plants, not meat.",
                        "Plants make their own food using sunlight, water, and air—this is called photosynthesis!",
                        "Roots drink water from the soil like tiny straws.",
                    ],
                    "safe_experiment": {
                        "title": "Sprout a Rajma / Moong Seed in Wet Cotton",
                        "adult_supervision_required": True,
                        "safety_note": "Ask an adult for 3 clean moong beans and a little damp cotton. Wash hands after gardening!",
                        "materials": ["Small clean bowl", "Damp cotton wool", "3 green moong seeds"],
                        "steps": [
                            "Place damp cotton in the small bowl.",
                            "Rest 3 moong seeds gently on top and place near a sunny window.",
                            "Check every morning for 3 days and draw the tiny green sprout!",
                        ],
                    },
                },
            ),
            # English Language Academy (Priority Module)
            Lesson(
                module_id=module_map["english-language-academy"].id,
                age_group="little_explorer",
                title="Phonics Fun & Everyday Greeting Words",
                summary="Practise letter sounds (A–Z), short words, and friendly daily phrases.",
                difficulty=1,
                estimated_minutes=6,
                content_json={
                    "level": "Age 5 — Sounds, Words & Short Phrases",
                    "phonics_cards": [
                        {"letter": "A", "sound": "/æ/ as in Apple", "word": "Apple", "emoji": "🍎", "phrase": "I like red apples."},
                        {"letter": "B", "sound": "/b/ as in Ball", "word": "Ball", "emoji": "⚽", "phrase": "Let us play ball."},
                        {"letter": "M", "sound": "/m/ as in Mango", "word": "Mango", "emoji": "🥭", "phrase": "Mango is sweet!"},
                        {"letter": "S", "sound": "/s/ as in Sun", "word": "Sun", "emoji": "☀️", "phrase": "The sun is bright."},
                    ],
                    "speaking_prompts": [
                        "Say: Good morning! How are you today?",
                        "Describe a picture: I see a happy yellow sun and a green tree.",
                        "Try politely: Please may I have some water? Thank you!",
                    ],
                },
            ),
            Lesson(
                module_id=module_map["english-language-academy"].id,
                age_group="super_explorer",
                title="Sentence Building, Past Tense & Confident Speaking",
                summary="Build richer sentences, master gentle grammar rules, and retell mini stories.",
                difficulty=2,
                estimated_minutes=10,
                content_json={
                    "level": "Age 7 — Sentence Formation, Vocabulary & Grammar",
                    "phonics_cards": [
                        {"letter": "Curious", "sound": "KYOO-ree-us", "word": "Curious", "emoji": "🔍", "phrase": "I am curious about how stars shine."},
                        {"letter": "Went", "sound": "Past tense of Go", "word": "Went", "emoji": "🏫", "phrase": "Yesterday I went to school with a smile."},
                        {"letter": "Brilliant", "sound": "BRIL-yunt", "word": "Brilliant", "emoji": "✨", "phrase": "That is a brilliant idea!"},
                        {"letter": "Grateful", "sound": "GRAYT-ful", "word": "Grateful", "emoji": "🙏", "phrase": "I am grateful for my family."},
                    ],
                    "speaking_prompts": [
                        "Fix the sentence gently: 'I goed to the park' -> Say it the right way!",
                        "Tell me 3 sentences about your favourite outdoor game.",
                        "Use the word 'curious' in your own sentence!",
                    ],
                },
            ),
            # Creativity & Problem Solving
            Lesson(
                module_id=module_map["creativity-problem-solving"].id,
                age_group="all",
                title="Big 'What If?' Imagination Lab & Riddles",
                summary="Open-ended creative prompts and brain-tickling riddles without rushing to one answer.",
                difficulty=2,
                estimated_minutes=8,
                content_json={
                    "hypotheticals": [
                        "What would happen if humans could fly like birds?",
                        "If you could invent a friendly helper robot for your home, what 3 kind jobs would it do?",
                        "What if trees could talk—what stories would the oldest tree in your park tell?",
                        "If rain tasted like your favourite fruit, what would happen to puddles and umbrellas?",
                    ],
                    "riddles": [
                        {"riddle": "I have hands but I cannot clap. I tell you when it is time to play. What am I?", "hint": "Look on the wall or someone's wrist!", "answer": "A clock"},
                        {"riddle": "The more you take away from me, the bigger I grow. What am I?", "hint": "Think about digging in the garden sand!", "answer": "A hole"},
                        {"riddle": "I have keys that open no locks, and you can play happy music on me. What am I?", "hint": "It has black and white keys!", "answer": "A piano"},
                    ],
                },
            ),
            # Daily Growth Coach
            Lesson(
                module_id=module_map["daily-growth-coach"].id,
                age_group="all",
                title="Kindness, Good Habits & Gratitude Missions",
                summary="Gentle daily real-world habits celebrating effort, manners, and family joy.",
                difficulty=1,
                estimated_minutes=5,
                content_json={
                    "missions": [
                        {"id": "brush", "title": "Sparkling Smile Mission", "category": "Hygiene", "emoji": "🪥", "prompt": "Did you brush your teeth nicely in the morning and wash hands before eating?"},
                        {"id": "magic_words", "title": "Magic Words Hero", "category": "Manners", "emoji": "💐", "prompt": "Use 'Please', 'Thank you', and 'Excuse me' with your family today!"},
                        {"id": "kindness", "title": "Kindness Helper", "category": "Kindness", "emoji": "🤝", "prompt": "Help put away your toys or share a turn happily with your brother/sister!"},
                        {"id": "outdoor", "title": "Sunshine Outdoor Play", "category": "Healthy Balance", "emoji": "🌳", "prompt": "After learning time, go play outside, draw on paper, or chat with Mummy and Papa!"},
                        {"id": "gratitude", "title": "Gratitude Star", "category": "Emotional Awareness", "emoji": "💛", "prompt": "Name one person or moment that made you smile today."},
                    ]
                },
            ),
        ]
        db.add_all(lessons_data)
        db.flush()

    # 3. Seed Verified Quiz Questions (Maths + General Knowledge + Science + Brain Games)
    if db.query(QuizQuestion).count() == 0:
        math_id = module_map["brain-maths-academy"].id
        gk_id = module_map["general-knowledge-world"].id
        sci_id = module_map["science-explorer"].id

        questions = [
            # Maths — Little Explorer (Age 5)
            QuizQuestion(
                module_id=math_id, age_group="little_explorer", category="Addition",
                question_text="You have 3 red apples 🍎🍎🍎 and get 2 more apples 🍎🍎. How many apples do you have in all?",
                options_json=["4", "5", "6", "3"], correct_answer="5",
                hint_text="Hold up 3 fingers, then count 2 more: 4... 5!",
                explanation_text="3 + 2 = 5 apples! Great counting!", difficulty=1,
            ),
            QuizQuestion(
                module_id=math_id, age_group="little_explorer", category="Shapes",
                question_text="Which shape has 3 straight sides and looks like a slice of pizza or a samosa?",
                options_json=["Circle", "Square", "Triangle", "Rectangle"], correct_answer="Triangle",
                hint_text="'Tri' means three! Count the 3 corners.",
                explanation_text="A triangle has 3 sides and 3 corners!", difficulty=1,
            ),
            QuizQuestion(
                module_id=math_id, age_group="little_explorer", category="Subtraction",
                question_text="There are 5 cute birds on a tree. 2 birds fly away. How many birds are left?",
                options_json=["2", "3", "4", "1"], correct_answer="3",
                hint_text="Show 5 fingers and fold down 2 fingers!",
                explanation_text="5 minus 2 equals 3 birds!", difficulty=1,
            ),
            QuizQuestion(
                module_id=math_id, age_group="little_explorer", category="Patterns",
                question_text="What comes next in this colour pattern? 🔵 🟡 🔵 🟡 🔵 ___",
                options_json=["🔵 Blue", "🟡 Yellow", "🟢 Green", "🔴 Red"], correct_answer="🟡 Yellow",
                hint_text="Say the pattern aloud: Blue, Yellow, Blue, Yellow, Blue...",
                explanation_text="Yellow comes right after Blue in this repeating pattern!", difficulty=1,
            ),
            # Maths — Super Explorer (Age 7)
            QuizQuestion(
                module_id=math_id, age_group="super_explorer", category="Multiplication",
                question_text="A tricycle has 3 wheels. How many wheels do 4 tricycles have altogether?",
                options_json=["9", "10", "12", "15"], correct_answer="12",
                hint_text="Skip-count by 3s four times: 3, 6, 9, ...!",
                explanation_text="4 × 3 = 12 wheels! Skip-counting makes multiplication fast.", difficulty=2,
            ),
            QuizQuestion(
                module_id=math_id, age_group="super_explorer", category="Division Readiness",
                question_text="You have 16 ladoos to share equally among 4 friends. How many ladoos does each friend get?",
                options_json=["3", "4", "5", "6"], correct_answer="4",
                hint_text="Think: 4 times what number equals 16?",
                explanation_text="16 ÷ 4 = 4 ladoos for each friend!", difficulty=2,
            ),
            QuizQuestion(
                module_id=math_id, age_group="super_explorer", category="Number Sequences",
                question_text="Find the missing number in the pattern: 5, 10, 15, 20, ___, 30",
                options_json=["22", "24", "25", "28"], correct_answer="25",
                hint_text="Each number grows by adding 5.",
                explanation_text="20 + 5 = 25! That is the 5-times counting pattern.", difficulty=2,
            ),
            QuizQuestion(
                module_id=math_id, age_group="super_explorer", category="Word Problem",
                question_text="Riya read 14 pages in the morning and 9 pages in the evening. How many pages did she read in total?",
                options_json=["21", "22", "23", "24"], correct_answer="23",
                hint_text="Add 14 + 10 = 24, then subtract 1 because 9 is one less than 10!",
                explanation_text="14 + 9 = 23 pages! Clever mental maths trick!", difficulty=3,
            ),
            # General Knowledge — Little Explorer (Age 5) — Verified 5-question daily quiz
            QuizQuestion(
                module_id=gk_id, age_group="little_explorer", category="Indian GK",
                question_text="Which colourful bird is the National Bird of India?",
                options_json=["Crow", "Peacock", "Pigeon", "Duck"], correct_answer="Peacock",
                hint_text="It has shiny blue and green feathers that open like a fan!",
                explanation_text="The Indian Peacock is the National Bird of India!", difficulty=1,
            ),
            QuizQuestion(
                module_id=gk_id, age_group="little_explorer", category="Animals",
                question_text="Which tall animal has a very long neck to reach leaves at the top of trees?",
                options_json=["Elephant", "Giraffe", "Lion", "Rabbit"], correct_answer="Giraffe",
                hint_text="It is the tallest land animal in the world!",
                explanation_text="A giraffe uses its long neck to munch high leaves!", difficulty=1,
            ),
            QuizQuestion(
                module_id=gk_id, age_group="little_explorer", category="Indian GK",
                question_text="How many colours are in the horizontal stripes of the Indian National Flag?",
                options_json=["2", "3", "4", "5"], correct_answer="3",
                hint_text="Saffron on top, white in the middle, and green at the bottom!",
                explanation_text="The Indian flag is called the Tiranga (Tricolour): saffron, white, and green, with a navy blue Ashoka Chakra in the centre.", difficulty=1,
            ),
            QuizQuestion(
                module_id=gk_id, age_group="little_explorer", category="Vehicles",
                question_text="Which vehicle travels on iron tracks and goes 'chug-chug' across cities?",
                options_json=["Boat", "Train", "Aeroplane", "Bicycle"], correct_answer="Train",
                hint_text="It has many coaches connected together at a railway station.",
                explanation_text="Trains travel along steel railway tracks!", difficulty=1,
            ),
            QuizQuestion(
                module_id=gk_id, age_group="little_explorer", category="Nature",
                question_text="What do honeybees collect from flowers to make sweet honey?",
                options_json=["Sand", "Nectar", "Snow", "Pebbles"], correct_answer="Nectar",
                hint_text="It is a sweet liquid tucked inside colourful flowers!",
                explanation_text="Honeybees collect sweet nectar from flowers and turn it into honey.", difficulty=1,
            ),
            # General Knowledge — Super Explorer (Age 7) — Verified 5-question daily quiz
            QuizQuestion(
                module_id=gk_id, age_group="super_explorer", category="Indian GK",
                question_text="What is the capital city of India?",
                options_json=["Mumbai", "New Delhi", "Bengaluru", "Kolkata"], correct_answer="New Delhi",
                hint_text="India Gate and Rashtrapati Bhavan are located in this city.",
                explanation_text="New Delhi is the capital city of India!", difficulty=2,
            ),
            QuizQuestion(
                module_id=gk_id, age_group="super_explorer", category="Space",
                question_text="Which planet in our Solar System is known as the 'Red Planet'?",
                options_json=["Venus", "Mars", "Jupiter", "Neptune"], correct_answer="Mars",
                hint_text="Its iron-rich dusty soil gives it a reddish glow.",
                explanation_text="Mars is called the Red Planet because of iron oxide (rust) dust on its surface!", difficulty=2,
            ),
            QuizQuestion(
                module_id=gk_id, age_group="super_explorer", category="Landmarks",
                question_text="In which Indian city is the famous white marble Taj Mahal located?",
                options_json=["Jaipur", "Agra", "Pune", "Chennai"], correct_answer="Agra",
                hint_text="It stands beside the Yamuna River in Uttar Pradesh.",
                explanation_text="The Taj Mahal is in Agra, Uttar Pradesh!", difficulty=2,
            ),
            QuizQuestion(
                module_id=gk_id, age_group="super_explorer", category="Inventions",
                question_text="Who are the famous brothers credited with flying the first powered aeroplane in 1903?",
                options_json=["The Wright Brothers", "The Newton Brothers", "The Solar Brothers", "The Edison Brothers"], correct_answer="The Wright Brothers",
                hint_text="Their first names were Orville and Wilbur.",
                explanation_text="Orville and Wilbur Wright made the first controlled powered flight in 1903!", difficulty=2,
            ),
            QuizQuestion(
                module_id=gk_id, age_group="super_explorer", category="Sports",
                question_text="How many players from one team are on the field at the same time in a standard cricket match?",
                options_json=["9", "10", "11", "12"], correct_answer="11",
                hint_text="It is the same number of players as in a football team!",
                explanation_text="A standard cricket team plays with 11 players on the field.", difficulty=2,
            ),
            # Science Explorer Quizzes
            QuizQuestion(
                module_id=sci_id, age_group="little_explorer", category="Human Body",
                question_text="Which part of our body pumps blood all day long, even while we sleep?",
                options_json=["Heart", "Elbow", "Ear", "Thumb"], correct_answer="Heart",
                hint_text="Put your hand gently on the left side of your chest to feel it beat!",
                explanation_text="Your heart beats steadily to pump blood through your whole body!", difficulty=1,
            ),
            QuizQuestion(
                module_id=sci_id, age_group="super_explorer", category="Plants",
                question_text="What is the process called by which green plants use sunlight to make their own food?",
                options_json=["Evaporation", "Photosynthesis", "Hibernation", "Gravity"], correct_answer="Photosynthesis",
                hint_text="'Photo' means light, and 'synthesis' means putting together!",
                explanation_text="Photosynthesis is how green plants turn sunlight, water, and carbon dioxide into food and oxygen.", difficulty=2,
            ),
        ]
        db.add_all(questions)
        db.flush()

    # 4. Seed Demo Parent & Both Children (Little Explorer Age 5 + Super Explorer Age 7)
    if settings.SEED_DEMO_DATA:
        parent = db.query(Parent).filter(Parent.email == settings.DEMO_PARENT_EMAIL).first()
        if not parent:
            now = datetime.now(timezone.utc)
            parent = Parent(
                email=settings.DEMO_PARENT_EMAIL,
                full_name="ZAK & AK Parent",
                password_hash=hash_secret(settings.DEMO_PARENT_PASSWORD),
                pin_hash=hash_secret(settings.DEMO_PARENT_PIN),
                consent_accepted=True,
                consent_accepted_at=now,
            )
            db.add(parent)
            db.flush()

            db.add(
                LanguageSetting(
                    parent_id=parent.id,
                    primary_language="en-IN",
                    secondary_language="hi",
                    regional_language_code=settings.DEFAULT_REGIONAL_LANGUAGE,
                    regional_language_name="Punjabi",
                    allow_language_switching=True,
                )
            )

            all_slugs = [m["slug"] for m in CORE_MODULES]

            # Child 1: Little Explorer (Age 5, Blue Robot)
            child1 = Child(
                parent_id=parent.id,
                name="AK",
                profile_title="Little Explorer",
                age=5,
                age_group="little_explorer",
                mascot="blue_robot",
                avatar_color="#3B82F6",
                device_label="Samsung Galaxy Tab A9 (Tablet 1)",
                learning_level="starter",
                stars=15,
            )
            # Child 2: Super Explorer (Age 7, Orange Robot)
            child2 = Child(
                parent_id=parent.id,
                name="ZAK",
                profile_title="Super Explorer",
                age=7,
                age_group="super_explorer",
                mascot="orange_robot",
                avatar_color="#F97316",
                device_label="Samsung Galaxy Tab A9 (Tablet 2)",
                learning_level="explorer",
                stars=22,
            )
            db.add_all([child1, child2])
            db.flush()

            for c, suggested_min, diff, rate in [
                (child1, 8, 1, 0.88),
                (child2, 12, 2, 0.94),
            ]:
                db.add(
                    ChildSetting(
                        child_id=c.id,
                        preferred_language="en-IN",
                        secondary_language="hi",
                        subtitles_enabled=True,
                        auto_read_aloud=True,
                        hint_first_mode=True,
                        sound_effects_enabled=True,
                        difficulty_level=diff,
                    )
                )
                db.add(
                    ParentControl(
                        child_id=c.id,
                        daily_limit_minutes=25 if c.age <= 5 else 35,
                        suggested_session_minutes=suggested_min,
                        enabled_modules_json=all_slugs,
                        module_limits_json={slug: 15 for slug in all_slugs},
                        is_paused=False,
                        strict_safety_mode=True,
                        data_retention_days=settings.DEFAULT_RETENTION_DAYS,
                        allow_microphone=True,
                    )
                )
                db.add(
                    VoiceSetting(
                        child_id=c.id,
                        stt_provider="auto",
                        tts_provider="auto",
                        voice_name_en="en-IN-friendly",
                        voice_name_hi="hi-IN-warm",
                        voice_name_regional="pa-IN-warm",
                        speaking_rate=rate,
                        pitch=1.06 if c.age <= 5 else 1.02,
                        push_to_talk_only=True,
                        store_raw_audio=False,
                    )
                )
                # Initial warm welcome badge & starter vocabulary
                db.add(
                    Achievement(
                        child_id=c.id,
                        badge_code="first_english_convo",
                        title=BADGE_CATALOG["first_english_convo"]["title"],
                        description=BADGE_CATALOG["first_english_convo"]["description"],
                        icon=BADGE_CATALOG["first_english_convo"]["icon"],
                        stars_awarded=5,
                        earned_at=now - timedelta(days=1),
                    )
                )
                for slug in all_slugs:
                    db.add(
                        LearningProgress(
                            child_id=c.id,
                            module_id=module_map[slug].id,
                            lessons_completed=1 if slug in ("english-language-academy", "science-explorer") else 0,
                            activities_completed=1 if slug in ("ai-conversation-buddy", "brain-maths-academy") else 0,
                            quizzes_taken=1 if slug == "general-knowledge-world" else 0,
                            quizzes_correct=1 if slug == "general-knowledge-world" else 0,
                            total_minutes=5.0 if slug in ("english-language-academy", "ai-conversation-buddy") else 0.0,
                            mastery_score=35.0 if slug in ("english-language-academy", "science-explorer") else 15.0,
                            last_activity_at=now - timedelta(hours=3),
                        )
                    )

            db.add_all(
                [
                    VocabularyProgress(
                        child_id=child1.id,
                        word="curious",
                        language="en-IN",
                        meaning="Wanting to learn and discover new things",
                        example_sentence="I am a curious Little Explorer!",
                        mastery_level=2,
                        practice_count=2,
                    ),
                    VocabularyProgress(
                        child_id=child1.id,
                        word="grateful",
                        language="en-IN",
                        meaning="Feeling thankful and happy for kindness",
                        example_sentence="I am grateful for my family.",
                        mastery_level=1,
                        practice_count=1,
                    ),
                    VocabularyProgress(
                        child_id=child2.id,
                        word="photosynthesis",
                        language="en-IN",
                        meaning="How green plants make food using sunlight, water, and air",
                        example_sentence="Green leaves use photosynthesis to grow.",
                        mastery_level=2,
                        practice_count=2,
                    ),
                    VocabularyProgress(
                        child_id=child2.id,
                        word="orbit",
                        language="en-IN",
                        meaning="The curved path a planet takes around the Sun",
                        example_sentence="Earth moves in an orbit around the Sun.",
                        mastery_level=3,
                        practice_count=3,
                    ),
                ]
            )
            db.commit()
