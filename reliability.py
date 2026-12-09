"""Bounded read-only recovery policies; no physical command replay."""

def transient_cloud_error(code):
    return code == "connection_or_json_error" or type(code) is int and code in (408, 500, 502, 503, 504)

def maintenance_retry_minutes(normal, failures):
    return min(normal, 15, 2 ** min(max(0, failures - 1), 4))

def reconnect_delay(base, fraction):
    # Randomize retries across devices without exceeding the existing 15-minute cap.
    return min(900, max(1, base * (0.8 + 0.4 * fraction)))

def recover_silent_connection(failures, last_status, connected_at, now, max_age, attempted, busy):
    # No prior status is also a valid reason to attempt one recovery.
    reference = max(last_status or 0, connected_at)
    return not attempted and not busy and failures >= 3 and now - reference >= max_age
