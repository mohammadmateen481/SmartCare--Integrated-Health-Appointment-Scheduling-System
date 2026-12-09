def send_sms(to, message):
    try:
        print("\n" + "=" * 50)
        print("SMS NOTIFICATION (SIMULATED)")
        print(f"To: {to}")
        print(f"Message: {message}")
        print("=" * 50 + "\n")

        return True

    except Exception as e:
        print(f"SMS error: {e}")
        return False