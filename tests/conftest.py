import sys
import types
from datetime import datetime, timezone


def _now():
    return datetime.now(timezone.utc)


dt_mod = types.ModuleType("homeassistant.util.dt")
dt_mod.now = _now
dt_mod.utcnow = _now
dt_mod.get_default_time_zone = lambda: timezone.utc

ha_util = types.ModuleType("homeassistant.util")
ha_util.dt = dt_mod

ha = types.ModuleType("homeassistant")
ha.util = ha_util

sys.modules["homeassistant"] = ha
sys.modules["homeassistant.util"] = ha_util
sys.modules["homeassistant.util.dt"] = dt_mod
