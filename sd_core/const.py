
import os 

TIME_OUT = 60
TMP_VERSION = "1.4.0"

PIPE_NAME = r'\\.\pipe\AppSocket'
SOCK_PATH = "/tmp/my_app.sock"

# DEVELOPMENT_MODE = 0 is for local development.
# DEVELOPMENT_MODE = 1 is for production.
DEVELOPMENT_MODE = 0
STAGING = 1
LOCAL_SERVER = 0 # 1 is using ralvie test server

INTERNAL = 0
FORCE_VERBOSE = False     # True = dev / False = producton

CACHE_KEY = "Sundial"
SETTINGS_CACHE_KEY = "settings_cache"
SERVER_PROTOCOL = 'http'

LOG_CLEAR_TIME = 180 #the days to clear old logs
EVENT_CLEAR_TIME = 180 #the days to clear event
EVENT_LIMITS_CLEAR = 5000 # Number of events to clear per batch

SYNC_TIME = 600 # 10 minutes
SCREEN_SHOT_SYNC_TIME = 60 # 1  minutes
STATUS_SYNC_TIME = 180 # 3 minutes
STATUS_SYNC_FIRST_TIME = 30 # 30 seconds

MAX_RETRIES = 3
DELAY_SECONDS = 3  # wait before retry

# 1 set up for configurable server setting
# 0 not set up for configurable server setting
CONFIG_SERVER = 0

PUBLIC_KEY = os.path.join(os.path.expanduser("~"),
                "Library", "Application Support", "Sundial", "sd-server", '{email}-{company_id}-public.pem')
HOST_TO_UPLOAD_SHOT_GET = "{protocol}://{host}/web/events/screenshot?fileFormat=json&userId={user_id}&companyId={company_id}"