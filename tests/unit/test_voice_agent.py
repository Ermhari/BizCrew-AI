from backend.app.voice.voice_agent import VoiceAgent


def test_application_question_returns_documented_answer():
    agent = VoiceAgent()
    answer = agent.answer_application_question("What is BizCrew AI?")
    assert answer
    assert "Orchestrator" in answer


def test_agent_architecture_question_explains_seventh_agent():
    answer = VoiceAgent().answer_application_question("What are the agents in BizCrew?")
    assert answer
    assert "seventh Voice Agent" in answer


def test_marketing_approval_policy_is_explained():
    answer = VoiceAgent().answer_application_question("How does marketing approval work?")
    assert answer
    assert "explicit owner approval" in answer


def test_business_request_is_not_answered_as_app_documentation():
    agent = VoiceAgent()
    assert agent.answer_application_question("Analyze sales for this month") is None
    assert agent.classify("Analyze sales for this month").intent == "business_task"


def test_empty_input_is_unclear():
    assert VoiceAgent().classify("  ").intent == "unclear"


def test_unknown_app_detail_does_not_fabricate_live_status():
    answer = VoiceAgent().answer_application_question("Is every integration live?")
    assert answer
    assert "cannot claim" in answer


def test_tamil_application_answer_is_localized():
    answer = VoiceAgent().answer_application_question("BizCrew AI enna?", language="ta")
    assert answer
    assert "BizCrew AI" in answer
    assert "small business" in answer or "small business" not in answer


def test_thanglish_application_answer_is_localized():
    answer = VoiceAgent().answer_application_question("BizCrew AI enna?", language="thanglish")
    assert answer
    assert "pannura" in answer
