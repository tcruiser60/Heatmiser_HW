"""Heatmiser HW Platform for Home Assistant."""
# Modified from climate.py for Home Assistant 2027.12
# This version only supports Touch Screen PRT-HW & TM-1

# V5 - 
# climate refferances now include 'native' as a prefix
# update refferances for the following - 
# _attr_temperature_unit, use _attr_native_temperature_unit 
# _attr_target_temperature, use _attr_native_target_temperature 

# Heatmiser Has PRT-HW with Water Heater and TM-1 with timer
# Both can be scheduled to switch on/off and have Away mode
# Neither have Temperature sensors. 

# PRT-HW
# Model = 4
# Program mode 00=5/2 01=7 day 02=countdown timer mode
# away_mode On/Off
# hot_water_state On/Off
# On/Off 00=off 01=on
# Key Lock 00=key unlock 01=keylocked
# Holiday Enable 00=not in holiday mode 01=in holiday mode
# Current hot water state 00=timer is off now 01=timer is on now


# TM-1 
# Model = 5
# Program mode 00=5/2 01=7 day 02=countdown timer mode
# away_mode On/Off
# On/Off 00=off 01=on
# Key Lock 00=key unlock 01=keylocked
# Holiday Enable 00=not in holiday mode 01=in holiday mode
# current_timer_state On/Off


# Both timer/hot water states are option 42 but 43 to write to PRTHW and 18 to write to TM-1

# From Home Assistant Dev - https://developers.home-assistant.io/docs/core/entity/water-heater/
#
# current_operation	  string None	    The current operation mode.
# operation_list	  List[str]	None	List of possible operation modes.
# supported_features  List[str]	NotImplementedError	List of supported features.
# is_away_mode_on	bool	None	The current status of away mode.

# States - 
#
# STATE_ELECTRIC
# STATE_GAS
# STATE_OFF

# Supported features
#
# TARGET_TEMPERATURE   Temperature can be set - NOT SUPPORTED
# OPERATION_MODE       Operation mode can be set
# AWAY_MODE            Away mode can be set

# Methods
#
# set_operation_mode or async_set_operation_mode
# Sets the operation mode of the water heater. Must be in the operation_list.

# turn_away_mode_on or async_turn_away_mode_on
# Set the water heater to away mode.

# turn_away_mode_off or async_turn_away_mode_off
# Set the water heater back to the previous operation mode. Turn off away mode.

# turn_on or async_turn_on
# Turns the water heater on.

# turn_off or async_turn_off
# Turns the water heater off.

from datetime import datetime
import logging
from typing import Any

from heatmiser_wifi import Heatmiser
import voluptuous as vol
import homeassistant.helpers.config_validation as cv

from homeassistant.components.water_heater import (
    STATE_GAS,
    STATE_OFF,
    WaterHeaterEntity,
    WaterHeaterEntityFeature,
    PLATFORM_SCHEMA,
)

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback


_LOGGER = logging.getLogger(__name__)

# entries from config file
from homeassistant.const import (
    CONF_HOST,
    CONF_PORT,
    CONF_PIN,
    #CONF_MAC,
    ATTR_FRIENDLY_NAME
    )

# Validation of the user's configuration
PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend({
    vol.Required(CONF_HOST): cv.string,
    vol.Optional(CONF_PORT, default=8068): cv.port,
    vol.Optional(CONF_PIN, default=0): cv.positive_int,
    #vol.Optional(CONF_MAC, default='00:1E:C0:00:4C:00'):cv.mac,
    vol.Optional(ATTR_FRIENDLY_NAME, default='_not_set_'): cv.string

})

def setup_platform(hass, config, add_entities, discovery_info=None):
    # Assign configuration variables.
    # The configuration check takes care they are present.
    host = config[CONF_HOST]
    port = config[CONF_PORT]
    pin = config[CONF_PIN]
    name = config[ATTR_FRIENDLY_NAME]

# Add devices
    add_entities([HeatmiserHW(host, port, pin, name)], True)
    #_LOGGER.debug("Entity added! ", name)

# ------------------- Define the device and its properties ---------------------

class HeatmiserHW(WaterHeaterEntity):

    def __init__(self, host, port, pin, name):
        self._heatmiser = Heatmiser(host,port,pin)
        self._heatmiser_info = []
        self._name = name

        self._attr_native_temperature_unit = UnitOfTemperature.CELSIUS
        self._attr_native_target_temperature = False
        self._attr_min_temp = False
        self._attr_max_temp = False
        
    @property
    def name(self):
        if self._name == '_not_set_':
            self._name = 'Heatmiser ' + self._heatmiser_info['model']
        return self._name
    
    @property
    def operation_list(self) -> list[str]:
        """Return the list of supported operation modes."""
        ha_modes = [
        STATE_OFF,
        STATE_GAS,
        ]
        return ha_modes
        
    @property
    def supported_features(self) -> WaterHeaterEntityFeature:
        """Return the list of supported features."""
        support_flags = WaterHeaterEntityFeature.OPERATION_MODE

        support_flags |= WaterHeaterEntityFeature.AWAY_MODE

        return support_flags
        
    @property
    def current_operation(self) -> str:
        """Return the current operation mode."""
        current_heat_mode = self._heatmiser_info['hot_water_state']
        if current_heat_mode == 'On':
            return STATE_GAS
        else:
            return STATE_OFF
            
    @property
    def is_away_mode_on(self):
        """Return True if away mode is on."""
        current_away_mode = self._heatmiser_info['away_mode']
        if current_away_mode == 'On':
            return True
        else:
            return False
    
    
    # ------------------- Set Working States -----------------------------------
            
    def set_operation_mode(self, operation_mode):
        """Set new target operation mode."""
        #_LOGGER.debug("Hot Water State Changed", operation_mode)
        if operation_mode not in self.operation_list:
            raise HomeAssistantError("Operation mode not supported")

        if operation_mode == 'off':
            hot_water_state = 'Off'
            #_LOGGER.debug("Setting STATE_OFF")
        elif operation_mode == 'gas':
            hot_water_state = 'On'
            #_LOGGER.debug("Setting STATE_ON")
        self._heatmiser.connect()
        self._heatmiser.set_value('hot_water_state', hot_water_state)
        #_LOGGER.debug("Hot Water State Changed")
        self._heatmiser_info = self._heatmiser.get_info() 
        self._heatmiser.disconnect()
        
    def turn_away_mode_on(self):
        """Turn away mode on."""
        #_LOGGER.debug("Setting away mode on")
        away_mode = 'On'
        self._heatmiser.connect()
        self._heatmiser.set_value('away_mode', away_mode)
        self._heatmiser_info = self._heatmiser.get_info()
        self._heatmiser.disconnect()

    def turn_away_mode_off(self):
        """Turn away mode off."""
        #_LOGGER.debug("Setting away mode off")
        away_mode = 'Off'
        self._heatmiser.connect()
        self._heatmiser.set_value('away_mode', away_mode)
        self._heatmiser_info = self._heatmiser.get_info()
        self._heatmiser.disconnect()
        
    def update(self):
        self._heatmiser.connect()
        self._heatmiser_info = self._heatmiser.get_info()
        #_LOGGER.debug("Device update ")
        self._heatmiser.disconnect()

        
        