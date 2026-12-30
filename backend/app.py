from flask import Flask, request, jsonify
from flask_cors import CORS
import re
import json
from ai_routes import ai_routes, generate_ai_response

app = Flask(__name__)
CORS(app)

app.register_blueprint(ai_routes)
# ============================================================
# TEXT PROCESSING
# ============================================================

SPELLING_MAP = {
    "resturant": "restaurant",
    "resturants": "restaurants",
    "restaurent": "restaurant",
    "restaurents": "restaurants",
    "cyber security": "cybersecurity",
    "cyber-security": "cybersecurity",
    "e commerce": "ecommerce",
    "e-commerce": "ecommerce",
    "web site": "website",
    "ai bot": "chatbot",
    "ai assistant": "chatbot"
}


def normalize(text):
    text = str(text or "").lower()

    for incorrect, correct in SPELLING_MAP.items():
        text = re.sub(
            r"\b" + re.escape(incorrect) + r"\b",
            correct,
            text
        )

    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_text(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def split_sentences(text):
    return [
        part.strip()
        for part in re.split(r"(?<=[.!?])\s+|\n+", text)
        if part.strip()
    ]


def contains_any(text, phrases):
    text = normalize(text)

    for phrase in phrases:
        phrase = normalize(phrase)

        if re.search(
            r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
            text
        ):
            return True

    return False


def find_evidence(text, phrases):
    for sentence in split_sentences(text):
        if contains_any(sentence, phrases):
            return sentence

    return ""


def make_item(title, evidence="", question="", priority="required"):
    return {
        "title": title,
        "evidence": evidence,
        "question": question,
        "priority": priority
    }


def unique_items(items):
    result = []
    seen = set()

    for item in items:
        key = item["title"].lower()

        if key not in seen:
            seen.add(key)
            result.append(item)

    return result


# ============================================================
# PROJECT DOMAIN RECOGNITION
# ============================================================

DOMAINS = {
    "Cybersecurity / Scam Detection Platform": [
        "cybersecurity", "scam detection", "fraud detection",
        "fake companies", "fake company", "phishing detection",
        "suspicious calls", "fake messages"
    ],

    "Restaurant Website": [
        "restaurant", "restaurants", "restaurant website",
        "restaurant business", "dining"
    ],

    "Food Delivery": [
        "food delivery", "deliver food", "online food ordering",
        "order food online"
    ],

    "AI Chatbot Platform": [
        "chatbot", "chat bot", "conversational ai",
        "ai chatbot", "virtual assistant"
    ],

    "Heritage Explorer": [
        "heritage explorer", "cultural heritage",
        "heritage website", "heritage sites",
        "historical monuments", "cultural explorer"
    ],

    "Cooking & Recipe Platform": [
        "recipe", "recipes", "cooking",
        "cookbook", "food recipes"
    ],

    "Wooden Business Website": [
        "wooden business", "wooden doors",
        "wooden windows", "wood products",
        "wooden products", "carpentry",
        "woodwork", "timber business"
    ],

    "E-commerce": [
        "ecommerce", "online store", "shopping cart",
        "shopping website", "buy products online"
    ],

    "Healthcare": [
        "healthcare", "hospital", "clinic",
        "medical", "patient portal"
    ],

    "Education": [
        "education", "learning platform", "online course",
        "student portal", "school management"
    ],

    "Booking System": [
        "booking system", "reservation system",
        "appointment booking", "ticket booking"
    ],

    "Travel & Tourism": [
        "travel website", "tourism", "tourist destinations",
        "tour packages", "travel planner"
    ],

    "Finance": [
        "finance", "financial", "banking",
        "investment", "expense tracker"
    ],

    "Social Networking": [
        "social network", "social media platform",
        "community platform"
    ],

    "Fitness & Wellness": [
        "fitness", "workout", "wellness",
        "exercise platform"
    ],

    "Real Estate": [
        "real estate", "property listings",
        "property portal"
    ],

    "Event Management": [
        "event management", "event registration"
    ],

    "Inventory Management": [
        "inventory management", "stock management",
        "warehouse management"
    ],

    "Mobile Application": [
        "mobile application", "mobile app",
        "android app", "ios app"
    ],

    "IoT / Hardware": [
        "iot", "internet of things",
        "hardware device", "sensor network"
    ],

    "Portfolio & Business Website": [
        "portfolio website", "business website",
        "company website"
    ]
}


def classify_projects(text):
    detected = []

    for domain, phrases in DOMAINS.items():
        if contains_any(text, phrases):
            detected.append(domain)

    if not detected:
        if contains_any(text, ["website", "web app", "web application"]):
            return ["Website"]

        return ["General Software Project"]

    return detected


# ============================================================
# FUNCTIONAL REQUIREMENT DETECTION
# ============================================================

FEATURES = {
    "Fake company detection": {
        "phrases": ["fake companies", "fake company",
                    "fraudulent companies", "company verification"],
        "question": "How should companies be verified as legitimate or fraudulent?"
    },

    "Suspicious call detection": {
        "phrases": ["fake calls", "fake call", "scam calls",
                    "fraud calls", "suspicious calls"],
        "question": "How should suspicious calls be identified?"
    },

    "Suspicious message detection": {
        "phrases": ["fake messages", "fake message",
                    "scam messages", "fraud messages",
                    "suspicious messages"],
        "question": "Should the system analyse message text, links or sender details?"
    },

    "Mobile number verification": {
        "phrases": ["mobile numbers", "phone numbers",
                    "mobile number", "phone number",
                    "number verification"],
        "question": "What information should be used to verify mobile numbers?"
    },

    "AI chatbot functionality": {
        "phrases": ["chatbot", "chat bot"],
        "question": "What specific tasks and questions should the chatbot handle?"
    },

    "Product photographs": {
        "phrases": ["product photographs", "product photos",
                    "product images"],
        "question": "Who will provide and upload the product photographs?"
    },

    "Product enquiry": {
        "phrases": ["quotation requests", "request a quote",
                    "product enquiry", "product inquiry"],
        "question": "How should customers submit quotation requests?"
    },

    "Recipe search": {
        "phrases": ["search recipes", "recipe search",
                    "search by ingredients",
                    "search recipes by ingredients"],
        "question": "Which search filters should be supported?"
    },

    "Recipe information": {
        "phrases": ["preparation steps", "cooking instructions",
                    "recipe instructions", "view preparation steps"],
        "question": "What information should each recipe display?"
    },

    "User authentication": {
        "phrases": ["user login", "user registration",
                    "sign up", "login system", "authentication"],
        "question": "Who should be allowed to create accounts and log in?"
    },

    "Online ordering": {
        "phrases": ["online ordering", "order online",
                    "place orders", "order food online"],
        "question": "How should online orders be received and processed?"
    },

    "Table reservations": {
        "phrases": ["table reservation", "table reservations",
                    "book a table", "reserve a table"],
        "question": "How should table availability and reservations be managed?"
    },

    "Menu display": {
        "phrases": ["restaurant menu", "food menu",
                    "display menu", "view menu"],
        "question": "What menu information and prices should be displayed?"
    },

    "Search functionality": {
        "phrases": ["search functionality", "search feature",
                    "search system", "search products"],
        "question": "What information should users be able to search?"
    },

    "Payment functionality": {
        "phrases": ["online payment", "payment gateway",
                    "payment integration", "pay online"],
        "question": "Which payment methods should be supported?"
    },

    "Admin dashboard": {
        "phrases": ["admin dashboard", "admin panel"],
        "question": "What should administrators be able to manage?"
    },

    "Notifications": {
        "phrases": ["notifications", "send alerts",
                    "notification system"],
        "question": "Which events should trigger notifications?"
    },

    "Interactive map": {
        "phrases": ["interactive map", "map integration",
                    "location map"],
        "question": "What locations should the map display?"
    },

    "Multilingual support": {
        "phrases": ["multilingual", "multiple languages",
                    "language support"],
        "question": "Which languages should the application support?"
    }
}


# ============================================================
# VAGUE REQUIREMENTS
# ============================================================

VAGUE_RULES = {
    "Design expectations": {
        "phrases": [
            "beautiful", "attractive", "modern",
            "good design", "professional design",
            "ai website style", "ai style"
        ],
        "question": "What visual style, colours and design references should be followed?"
    },

    "Security expectations": {
        "phrases": [
            "highly secure", "very secure",
            "strong security", "secure website"
        ],
        "question": "What security measures are required?"
    },

    "Performance expectations": {
        "phrases": [
            "fast", "high performance",
            "highly scalable", "quick loading"
        ],
        "question": "What performance and loading-speed targets are expected?"
    },

    "Usability expectations": {
        "phrases": [
            "user friendly", "user-friendly",
            "easy to use", "simple interface"
        ],
        "question": "What usability and accessibility requirements should the interface meet?"
    },

    "Automation expectations": {
        "phrases": ["automated", "automatic", "automatically"],
        "question": "Which tasks should be automated?"
    },

    "Project timeline": {
        "phrases": [
            "soon", "as soon as possible",
            "urgent", "immediately"
        ],
        "question": "What is the exact deadline and are there important milestones?"
    }
}


# ============================================================
# UNIVERSAL PROJECT DECISIONS
# ============================================================

UNIVERSAL_RULES = {
    "Project timeline": {
        "phrases": [
            "deadline", "launch date", "delivery date",
            "project duration", "milestones", "weeks", "months"
        ],
        "question": "What is the expected project deadline and are there any important milestones?"
    },

    "Project deliverables": {
        "phrases": [
            "deliverables", "source code",
            "documentation", "deployment",
            "working application"
        ],
        "question": "What exactly should be delivered, such as source code, documentation, deployment or a working application?"
    },

    "Acceptance criteria": {
        "phrases": [
            "acceptance criteria", "success criteria",
            "approval criteria", "testing criteria"
        ],
        "question": "How will the client decide whether the completed project meets expectations?"
    },

    "Maintenance and support": {
        "phrases": [
            "maintenance", "ongoing support",
            "post launch support", "technical support"
        ],
        "question": "Is maintenance or technical support required after delivery? If yes, for how long?"
    }
}


# ============================================================
# DOMAIN-SPECIFIC DECISIONS
# ============================================================

DOMAIN_REQUIREMENTS = {
    "Cybersecurity / Scam Detection Platform": {
        "Detection method": {
            "phrases": [
                "detection method", "verification algorithm",
                "fraud detection model"
            ],
            "question": "Should detection use existing databases, manual rules, machine learning or external verification services?"
        },

        "Risk scoring": {
            "phrases": [
                "risk score", "risk scoring", "threat score"
            ],
            "question": "Should users receive a risk score and an explanation of why something was flagged?"
        },

        "Privacy and data handling": {
            "phrases": [
                "data privacy", "privacy policy",
                "data retention"
            ],
            "question": "How should submitted phone numbers, messages and company information be stored or protected?"
        },

        "Verification sources": {
            "phrases": [
                "verification database", "trusted database",
                "external verification api"
            ],
            "question": "Which trusted data sources should the platform use for verification?"
        }
    },

    "Restaurant Website": {
        "Restaurant menu": {
            "phrases": ["restaurant menu", "food menu", "display menu"],
            "question": "What menu items, categories and prices should be displayed?"
        },

        "Restaurant information": {
            "phrases": [
                "restaurant address", "contact details",
                "restaurant location", "opening hours"
            ],
            "question": "What restaurant location, contact information and opening hours should be displayed?"
        },

        "Table reservations": {
            "phrases": [
                "table reservation", "table reservations",
                "book a table"
            ],
            "question": "Should customers be able to reserve tables online?"
        },

        "Online ordering": {
            "phrases": [
                "online ordering", "order food online"
            ],
            "question": "Should customers be able to order food online?"
        },

        "Restaurant coverage": {
            "phrases": [
                "single restaurant", "multiple restaurants",
                "restaurant branches"
            ],
            "question": "Will the website represent one restaurant, multiple branches or multiple independent restaurants?"
        }
    },

    "AI Chatbot Platform": {
        "Chatbot purpose": {
            "phrases": [
                "chatbot purpose", "chatbot tasks",
                "chatbot functionality"
            ],
            "question": "What should the chatbot do, and who will use it?"
        },

        "AI response source": {
            "phrases": [
                "external ai", "ai api", "predefined responses",
                "custom knowledge base"
            ],
            "question": "Should the chatbot use an external AI service, predefined responses or business-specific information?"
        },

        "Conversation input": {
            "phrases": [
                "text input", "voice input",
                "speech recognition"
            ],
            "question": "Should users communicate through text, voice or both?"
        },

        "Conversation history": {
            "phrases": [
                "conversation history", "chat history",
                "save conversations"
            ],
            "question": "Should conversations be stored, and for how long?"
        }
    },

    "Heritage Explorer": {
        "Heritage content": {
            "phrases": [
                "heritage information", "heritage history",
                "historical significance"
            ],
            "question": "What information should each heritage entry contain?"
        },

        "Heritage categories": {
            "phrases": [
                "heritage categories", "types of heritage"
            ],
            "question": "Which heritage categories should visitors be able to explore?"
        },

        "Heritage media": {
            "phrases": [
                "heritage photographs", "heritage videos",
                "audio guides"
            ],
            "question": "Should heritage entries include photographs, videos or audio?"
        },

        "Location discovery": {
            "phrases": [
                "interactive map", "heritage map"
            ],
            "question": "Should visitors be able to explore heritage locations through an interactive map?"
        }
    },

    "Cooking & Recipe Platform": {
        "Recipe categories": {
            "phrases": [
                "recipe categories", "cuisine categories",
                "meal categories"
            ],
            "question": "How should recipes be organised?"
        },

        "Recipe management": {
            "phrases": [
                "manage recipes", "add and edit recipes"
            ],
            "question": "Who should be able to add, edit or remove recipes?"
        }
    },

    "Wooden Business Website": {
        "Product specifications": {
            "phrases": [
                "product dimensions", "wood types",
                "product materials"
            ],
            "question": "Should product pages include dimensions, materials and wood types?"
        },

        "Business information": {
            "phrases": [
                "business address", "contact details",
                "operating hours"
            ],
            "question": "What business and contact information should be displayed?"
        }
    },

    "E-commerce": {
        "Product catalogue": {
            "phrases": [
                "product catalogue", "product catalog",
                "product listings"
            ],
            "question": "What products should be listed?"
        },

        "Shopping cart": {
            "phrases": ["shopping cart", "add to cart"],
            "question": "Should customers be able to add multiple products to a cart?"
        },

        "Order management": {
            "phrases": ["order management", "order tracking"],
            "question": "How should orders be managed?"
        }
    }
}


# ============================================================
# OPTIONAL SUGGESTIONS
# ============================================================

OPTIONAL_RULES = {
    "Cybersecurity / Scam Detection Platform": {
        "Scam reporting": "Should users be able to report suspected scams?",
        "Safety awareness": "Would you like educational content about online scams?",
        "Threat alerts": "Should users receive alerts about newly reported threats?"
    },

    "Restaurant Website": {
        "Customer reviews": "Should customers be able to leave reviews?",
        "Photo gallery": "Would you like a restaurant and food photo gallery?",
        "Loyalty programme": "Would you like a customer loyalty programme?"
    },

    "AI Chatbot Platform": {
        "Multilingual chatbot": "Should the chatbot support multiple languages?",
        "Voice responses": "Should the chatbot provide spoken responses?",
        "Human handover": "Should users be able to contact a human representative?"
    },

    "Heritage Explorer": {
        "Audio guides": "Would you like audio guides for heritage locations?",
        "Virtual tours": "Would you like virtual tours of selected heritage sites?",
        "Visitor reviews": "Should visitors be able to submit reviews?"
    },

    "Cooking & Recipe Platform": {
        "Meal planner": "Would you like a weekly meal planner?",
        "Nutrition calculator": "Would you like nutritional calculations?",
        "Shopping list": "Should users be able to generate ingredient shopping lists?"
    },

    "Wooden Business Website": {
        "Online ordering": "Would you like customers to order products online?",
        "Custom quotation calculator": "Would you like an automated quotation calculator?"
    },

    "Website": {
        "Contact form": "Would you like visitors to contact you through a form?",
        "Analytics dashboard": "Would you like to monitor visitor activity?"
    }
}


# ============================================================
# BUDGET AND QUANTITY EXTRACTION
# ============================================================

BUDGET_PATTERN = re.compile(
    r"(?:budget(?:\s+is|\s+of)?\s*(?:is|:)?\s*"
    r"(?:rs\.?|inr|₹)?\s*[\d,]+(?:\s*(?:rs\.?|inr))?"
    r"|(?:rs\.?|inr|₹)\s*[\d,]+)",
    re.IGNORECASE
)


def extract_budgets(text):
    budgets = []

    for match in BUDGET_PATTERN.finditer(text):
        evidence = match.group().strip()
        number = re.search(r"[\d,]+", evidence)

        if number:
            budgets.append({
                "amount": int(number.group().replace(",", "")),
                "evidence": evidence
            })

    return budgets


QUANTITY_RULES = {
    "Existing recipe content": r"\b[\d,]+\s+(?:existing\s+)?recipes?\b",
    "Geographical coverage": r"\b[\d,]+\s+states?\b",
    "Product quantity": r"\b[\d,]+\s+products?\b",
    "Destination quantity": r"\b[\d,]+\s+destinations?\b",
    "Language quantity": r"\b[\d,]+\s+languages?\b"
}


def extract_quantities(text):
    items = []

    for title, pattern in QUANTITY_RULES.items():
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            items.append(
                make_item(title, match.group())
            )

    return items


# ============================================================
# CONFIRMED REQUIREMENTS
# ============================================================

def extract_confirmed(text, project_types):
    confirmed = []
    sentences = split_sentences(text)

    purpose = ""

    for sentence in sentences:
        if contains_any(sentence, [
            "i want", "i need", "we want", "we need",
            "create", "build", "develop", "design"
        ]):
            purpose = sentence
            break

    if not purpose and sentences:
        purpose = sentences[0]

    if purpose:
        confirmed.append(
            make_item("Project purpose", purpose)
        )

    # Check every feature independently. This allows one
    # sentence to contain multiple confirmed requirements.
    for title, rule in FEATURES.items():
        evidence = find_evidence(text, rule["phrases"])

        if evidence:
            confirmed.append(
                make_item(
                    title,
                    evidence,
                    rule["question"]
                )
            )

    # Detect explicit domain-specific requirements.
    for domain in project_types:
        for title, rule in DOMAIN_REQUIREMENTS.get(domain, {}).items():
            evidence = find_evidence(text, rule["phrases"])

            if evidence:
                confirmed.append(
                    make_item(
                        title,
                        evidence,
                        rule["question"]
                    )
                )

    confirmed.extend(extract_quantities(text))

    budgets = extract_budgets(text)

    if budgets:
        confirmed.append(
            make_item(
                "Project budget",
                budgets[0]["evidence"],
                "Is this the final approved project budget?"
            )
        )

    return unique_items(confirmed)


# ============================================================
# UNCLEAR REQUIREMENTS
# ============================================================

def extract_unclear(text):
    unclear = []

    for title, rule in VAGUE_RULES.items():
        evidence = find_evidence(text, rule["phrases"])

        if evidence:
            unclear.append(
                make_item(
                    title,
                    evidence,
                    rule["question"],
                    "high"
                )
            )

    return unique_items(unclear)


# ============================================================
# MISSING REQUIREMENTS
# ============================================================

def extract_missing(text, project_types, confirmed, unclear):
    missing = []

    occupied = {
        item["title"].lower()
        for item in confirmed + unclear
    }

    def evaluate(title, rule):
        if title.lower() in occupied:
            return

        if not contains_any(text, rule["phrases"]):
            missing.append(
                make_item(
                    title,
                    "",
                    rule["question"],
                    "required"
                )
            )

    for title, rule in UNIVERSAL_RULES.items():
        evaluate(title, rule)

    for domain in project_types:
        for title, rule in DOMAIN_REQUIREMENTS.get(domain, {}).items():
            evaluate(title, rule)

    return unique_items(missing)


# ============================================================
# OPTIONAL REQUIREMENTS
# ============================================================

def extract_optional(text, project_types):
    optional = []

    for domain in project_types:
        for title, question in OPTIONAL_RULES.get(domain, {}).items():

            if not contains_any(text, [title]):
                optional.append(
                    make_item(
                        title,
                        "",
                        question,
                        "optional"
                    )
                )

    return unique_items(optional)


# ============================================================
# CONTRADICTION DETECTION
# ============================================================

def extract_contradictions(text):
    contradictions = []

    budgets = extract_budgets(text)
    distinct_budgets = {}

    for budget in budgets:
        distinct_budgets[budget["amount"]] = budget["evidence"]

    if len(distinct_budgets) > 1:
        contradictions.append(
            make_item(
                "Potentially conflicting budgets",
                " / ".join(distinct_budgets.values()),
                "Which budget is the final approved amount?",
                "critical"
            )
        )

    conflict_rules = [
        {
            "title": "Conflicting login requirements",
            "first": ["login required", "must log in"],
            "second": ["no login", "without login"],
            "question": "Should users be required to log in?"
        },
        {
            "title": "Conflicting device requirements",
            "first": ["desktop only"],
            "second": [
                "mobile only", "support mobile devices",
                "mobile friendly", "mobile-friendly"
            ],
            "question": "Should the application support desktop, mobile or both?"
        },
        {
            "title": "Conflicting connectivity requirements",
            "first": ["online only", "internet required"],
            "second": ["offline only", "no internet connection"],
            "question": "Should the application work online, offline or both?"
        }
    ]

    for rule in conflict_rules:
        first = find_evidence(text, rule["first"])
        second = find_evidence(text, rule["second"])

        if first and second:
            contradictions.append(
                make_item(
                    rule["title"],
                    f"{first} / {second}",
                    rule["question"],
                    "critical"
                )
            )

    return unique_items(contradictions)


# ============================================================
# MAIN ANALYSIS ENGINE
# ============================================================

def analyze_project_with_ai(text):
    prompt = """
Analyze the following client request as a project scope analyst.

Identify:
1. confirmed: explicitly stated requirements only.
2. unclear: requirements that are vague or ambiguous.
3. missing: important project decisions that need clarification.
4. optional: useful suggestions that are not confirmed requirements.
5. contradictions: genuinely conflicting client statements.

Understand the actual project domain and adapt the analysis to it.
Do not invent client-approved features, budgets or deadlines.
Use evidence from the original request for confirmed requirements
and contradictions. Do not treat missing features as confirmed.

Return ONLY valid JSON in this format:

{
  "project_type": "Specific project name",
  "summary": "Short project summary",
  "confirmed": [
    {
      "title": "Requirement name",
      "evidence": "Original client wording",
      "question": "",
      "priority": "required"
    }
  ],
  "unclear": [
    {
      "title": "Unclear requirement",
      "evidence": "Relevant wording",
      "question": "Clarification question",
      "priority": "required"
    }
  ],
  "missing": [
    {
      "title": "Missing decision",
      "evidence": "",
      "question": "Clarification question",
      "priority": "required"
    }
  ],
  "optional": [
    {
      "title": "Optional suggestion",
      "evidence": "",
      "question": "Suggestion for consideration",
      "priority": "optional"
    }
  ],
  "contradictions": [
    {
      "title": "Contradiction",
      "evidence": "Conflicting client statements",
      "question": "Resolution question",
      "priority": "critical"
    }
  ]
}

Client request:
""" + text

    try:
        response = generate_ai_response(prompt)

        response = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response.strip()
        )

        data = json.loads(response)

        if not isinstance(data, dict):
            raise ValueError("Invalid AI analysis format.")

        project_type = data.get("project_type") or "General Project"

        result = {
            "project": project_type,
            "project_type": project_type,
            "project_types": [project_type],
            "analysis_type": "GEMINI AI-POWERED ANALYSIS",
            "summary": data.get("summary", "")
        }

        for category in [
            "confirmed",
            "unclear",
            "missing",
            "optional",
            "contradictions"
        ]:
            items = data.get(category, [])

            if not isinstance(items, list):
                items = []

            result[category] = [
                make_item(
                    title=str(item.get("title", "")),
                    evidence=str(item.get("evidence", "")),
                    question=str(item.get("question", "")),
                    priority=item.get("priority", "required")
                )
                for item in items
                if isinstance(item, dict) and item.get("title")
            ]

        total = (
            len(result["confirmed"])
            + len(result["unclear"])
            + len(result["missing"])
            + len(result["contradictions"])
        )

        result["coverage"] = (
            round(len(result["confirmed"]) / total * 100)
            if total else 0
        )

        result["coverage_note"] = (
            "Percentage of identified items classified as confirmed. "
            "Not a guarantee of project readiness."
        )

        result["total_questions"] = sum(
            1
            for category in ["unclear", "missing", "contradictions"]
            for item in result[category]
            if item["question"]
        )

        return result
    except Exception as error:
        print("AI analysis failed:", error)

        return {
            "error": "AI analysis is temporarily unavailable. Please try again.",
            "analysis_type": "AI ANALYSIS FAILED",
            "project": "Project Analysis",
            "project_type": "Project Analysis",
            "project_types": [],
            "summary": "",
            "confirmed": [],
            "unclear": [],
            "missing": [],
            "optional": [],
            "contradictions": [],
            "coverage": 0,
            "coverage_note": "Analysis could not be completed.",
            "total_questions": 0
        }
# ============================================================
# API ROUTES
# ============================================================

@app.get("/health")
def health():
    return jsonify({"status": "running"})


@app.post("/analyze")
def analyze():
    data = request.get_json(silent=True) or {}
    text = clean_text(data.get("request", ""))

    if not text:
        return jsonify({
            "error": "Please enter a client request."
        }), 400

    return jsonify(analyze_project_with_ai(text))


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )