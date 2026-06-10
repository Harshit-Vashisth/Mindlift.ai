import random

class CBTSession:
    def __init__(self, session_number, mistral_pipe, empathy_evaluator, phq8_analyzer):
        self.session_number = session_number
        self.cbt_pipe = mistral_pipe
        self.empathy = empathy_evaluator
        self.phq = phq8_analyzer

        self.sessions_phases = {
            1: ["start", "mood", "thoughts", "challenge", "coping", "summary"],
            2: ["mood_review", "thoughts_review", "link_feelings", "summary"],
            3: ["identify_distortion", "reframe_thought", "reflection", "summary"],
            4: ["explore_actions", "choose_activity", "reflect_mood", "summary"],
            5: ["identify_values", "link_activities", "motivation", "summary"],
            6: ["inner_critic", "self_kindness", "calming_exercise", "summary"],
            7: ["review_progress", "identify_helpful_strategies", "adjust_goals", "summary"],
            8: ["reframe_thoughts", "challenge_beliefs", "balanced_view", "summary"],
            9: ["strengths_review", "early_warnings", "prevention_plan", "summary"],
            10: ["maintenance_habits", "social_support", "connection_reflection", "summary"],
            11: ["self_coaching", "confidence_building", "future_visualization", "summary"],
            12: ["journey_reflection", "celebrate_growth", "farewell", "summary"]
        }

        self.phq8_questions_by_session = {
            1: [
                "Over the past couple of weeks, have you found yourself losing interest or enjoyment in things you usually like?",
                "Lately, have you felt more down or hopeless than usual?",
                "Have you had any trouble sleeping — like falling asleep, staying asleep, or sleeping too much?",
                "Do you find yourself feeling low on energy or easily tired these days?",
                "How has your appetite been — eating less or more than normal?",
                "Have you been hard on yourself, or felt like you've let yourself or others down recently?",
                "Do you notice it's been harder to focus?",
                "Have you been moving or speaking slower or feeling restless?"
            ],
            4: [
                "In the last two weeks, have you noticed less enjoyment in your activities?",
                "Have feelings of sadness or hopelessness been showing up lately?",
                "How's your sleep been?",
                "Have your energy levels been lower?",
                "Has your appetite changed?",
                "Have you felt guilty or disappointed in yourself?",
                "Is it difficult to concentrate recently?",
                "Have you been feeling slowed down or more restless?"
            ],
            8: [
                "Recently, have you felt less interested in things that normally make you happy?",
                "Have you felt sad or hopeless?",
                "How has your sleep been?",
                "Do you feel tired during the day?",
                "Have your eating habits changed?",
                "Have you been feeling guilty or worthless?",
                "Has your ability to focus changed?",
                "Have you been feeling restless or slowed down?"
            ],
            12: [
                "Over the last couple of weeks, have you been enjoying your activities as much as before?",
                "Have feelings of sadness or emptiness been showing up recently?",
                "How's your sleep quality been?",
                "Have you been feeling tired or lacking energy?",
                "Has your appetite changed?",
                "Have you been judging yourself harshly?",
                "Do you find it hard to stay focused lately?",
                "Have you felt slowed down or fidgety?"
            ]
        }

        self.session_phase = self.sessions_phases[self.session_number][0]
        self.chat_history = ""
        self.phq_phase = 0

    def build_prompt(self, user_input, phase, history):
        base = """
You are a professional CBT (Cognitive Behavioral Therapy) counselor.
- Respond in 3–5 sentences.
- Be empathetic, calm, and supportive.
- Ask short reflective questions to explore feelings and thoughts.
- Focus on understanding emotions.
"""

        tasks = {
            1: {
                "start": "Comfort the user and give a brief CBT introduction. Then ask how they feel today.",
                "mood": "Ask user to rate their mood 1–10.",
                "thoughts": "Explore what thoughts or events brought them here.",
                "challenge": "Help reframe negative thoughts.",
                "coping": "Suggest one small positive action.",
                "summary": "Summarize and close warmly."
            },
            2: {
                "mood_review": "Ask how their week has been emotionally.",
                "thoughts_review": "Explore recurring thoughts or triggers.",
                "link_feelings": "Help link thoughts with feelings.",
                "summary": "Summarize."
            },
            3: {
                "identify_distortion": "Help user identify a cognitive distortion.",
                "reframe_thought": "Guide them to reframe gently.",
                "reflection": "Ask what they notice.",
                "summary": "Summarize."
            },
            4: {
                "explore_actions": "Discuss link between actions and emotions.",
                "choose_activity": "Encourage one activity.",
                "reflect_mood": "Ask how action affects mood.",
                "summary": "Summarize."
            },
            5: {
                "identify_values": "Ask what matters to the user.",
                "link_activities": "Connect values to actions.",
                "motivation": "Ask what motivates them.",
                "summary": "Summarize."
            },
            6: {
                "inner_critic": "Discuss inner critic.",
                "self_kindness": "Encourage self-compassion.",
                "calming_exercise": "Give grounding strategy.",
                "summary": "Summarize."
            },
            7: {
                "review_progress": "Ask about progress.",
                "identify_helpful_strategies": "Explore helpful strategies.",
                "adjust_goals": "Ask if they want to adjust goals.",
                "summary": "Summarize."
            },
            8: {
                "reframe_thoughts": "Strengthen realistic thinking.",
                "challenge_beliefs": "Gently question beliefs.",
                "balanced_view": "Encourage balanced thinking.",
                "summary": "Summarize."
            },
            9: {
                "strengths_review": "Ask about strengths.",
                "early_warnings": "Identify early warning signs.",
                "prevention_plan": "Create prevention steps.",
                "summary": "Summarize."
            },
            10: {
                "maintenance_habits": "Discuss habits.",
                "social_support": "Ask about support system.",
                "connection_reflection": "Reflect on connection quality.",
                "summary": "Summarize."
            },
            11: {
                "self_coaching": "Teach self-coaching.",
                "confidence_building": "Build confidence.",
                "future_visualization": "Visualize future self.",
                "summary": "Summarize."
            },
            12: {
                "journey_reflection": "Reflect on journey.",
                "celebrate_growth": "Celebrate growth.",
                "farewell": "End warmly.",
                "summary": "Summarize and close warmly."
            }
        }

        task = tasks[self.session_number].get(phase, "Summarize.")
        short_history = "\n".join(history.split("\n")[-4:])

        prompt = f"""{base}

Conversation so far:
{short_history}

Your current goal: {task}

User: {user_input}
Counselor:"""
        return prompt

    def cbt_conversation(self, user_input):
        # Empathy rewriting → PURE user message rewriting if harsh
        rewritten = self.empathy.rewrite_if_needed(user_input)
        user_input_for_use = rewritten

        if self.session_number == 1 and self.session_phase == "start":
            reply = (
                "Hi there! I'm glad you're here today. CBT helps us understand the connection "
                "between thoughts and feelings. How are you feeling right now?"
            )
            self.chat_history += f"\nUser: {user_input_for_use}\nCounselor: {reply}"
            self.session_phase = self.sessions_phases[self.session_number][1]
            return reply

        if self.session_number in self.phq8_questions_by_session:
            qs = self.phq8_questions_by_session[self.session_number]
            if random.random() < 0.25 and self.phq_phase < len(qs):
                q = qs[self.phq_phase]
                self.phq_phase += 1
                return random.choice([
                    f"That reminds me — {q.lower()}",
                    f"By the way, {q.lower()}",
                    f"I wonder, {q.lower()}",
                    f"Just curious, {q.lower()}"
                ])

        phases = self.sessions_phases[self.session_number]
        idx = phases.index(self.session_phase)
        next_phase = phases[idx + 1] if idx < len(phases) - 1 else "summary"

        prompt = self.build_prompt(user_input_for_use, self.session_phase, self.chat_history)
        gen = self.cbt_pipe(prompt)[0]['generated_text']
        reply = gen.split("Counselor:")[-1].split("User:")[0].strip()

        phq8_output = self.phq.detect_phq8(self.chat_history + f"\n{user_input_for_use}")
        self.chat_history += f"\nUser: {user_input_for_use}\nCounselor: {reply}"

        self.session_phase = next_phase
        return reply, phq8_output


def start_cbt_session(username, models, phq_analyzer, empathy_service, memory_manager):
    """Start a CBT counseling session"""
    mistral_pipe = models.get('mistral_pipe')
    if mistral_pipe is None:
        print("❌ Error: Mistral pipeline not available. Cannot start session.")
        return
    
    # Start with session 1
    session = CBTSession(
        session_number=1,
        mistral_pipe=mistral_pipe,
        empathy_evaluator=empathy_service,
        phq8_analyzer=phq_analyzer
    )
    
    print(f"\nWelcome, {username}! Starting your CBT counseling session.")
    print("Type 'exit' to end the session.\n")
    
    while True:
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ['exit', 'quit', 'end']:
                print("\nThank you for your session today. Take care! 💚\n")
                break
            
            if not user_input:
                continue
            
            # Get response from CBT session
            result = session.cbt_conversation(user_input)
            if isinstance(result, tuple):
                reply, phq8_output = result
                print(f"\nCounselor: {reply}")
                if phq8_output:
                    print(f"\n🧠 PHQ-8 Analysis: {phq8_output}\n")
            else:
                print(f"\nCounselor: {result}\n")
                
        except (EOFError, KeyboardInterrupt):
            print("\n\nSession interrupted. Take care! 💚\n")
            break
        except Exception as e:
            print(f"\n⚠️  Error: {e}\n")
            print("Please try again or type 'exit' to end the session.\n")

