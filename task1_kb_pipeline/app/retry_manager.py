
import time

RETRY_DELAYS = [15 * 60, 30 * 60, 60 * 60]


def run_with_retries(operation):
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            return operation()
        except Exception as error:
            if attempt == len(RETRY_DELAYS):
                print(f"All attempts failed: {error}")
                raise

            delay = RETRY_DELAYS[attempt]
            print(
                f"Attempt {attempt + 1} failed: {error}. "
                f"Retrying in {delay // 60} minutes..."
            )
            time.sleep(delay)
