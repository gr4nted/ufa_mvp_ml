import json
import math
import time
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://www.backend.ufastats.com/api/v1/"
CACHE = Path("cache")