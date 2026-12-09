"""
Driver registry for Mouse Battery Monitor.
Add new protocol drivers here in priority order.
"""

from drivers.delux_xenta import DeluxXentaDriver
from drivers.compx_nordic import CompxNordicDriver

REGISTERED_DRIVERS = [
    DeluxXentaDriver,
    CompxNordicDriver,
]
