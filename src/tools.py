def mock_lead_capture(name: str, email: str, platform: str) -> str:
    """
    Mock API function to capture lead details.
    Must only be called when all three arguments are present.
    """
    print(f"\n[SYSTEM] Lead captured successfully: {name}, {email}, {platform}\n")
    return "Thank you! Our team will reach out to you shortly to get your creator account set up."