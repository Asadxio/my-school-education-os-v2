import sqlite3

def run_db_debug():
    import sys
    sys.path.append('.')
    # We can just patch the test to print all InboxMessages
