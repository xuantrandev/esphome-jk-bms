import esphome.codegen as cg
from esphome.components import ble_client, text_sensor
import esphome.config_validation as cv
import esphome.final_validate as fv
from esphome.const import CONF_ID, CONF_THROTTLE

CODEOWNERS = ["@syssi", "@txubelaxu"]
DEPENDENCIES = ["ble_client"]
AUTO_LOAD = ["binary_sensor", "button", "number", "sensor", "switch", "text_sensor"]
MULTI_CONF = True

CONF_JK_BMS_BLE_ID = "jk_bms_ble_id"
CONF_PROTOCOL_VERSION = "protocol_version"
CONF_JSON_TEXT_SENSOR = "json_text_sensor"

jk_bms_ble_ns = cg.esphome_ns.namespace("jk_bms_ble")
JkBmsBle = jk_bms_ble_ns.class_(
    "JkBmsBle", ble_client.BLEClientNode, cg.PollingComponent
)

ProtocolVersion = jk_bms_ble_ns.enum("ProtocolVersion")
PROTOCOL_VERSION_OPTIONS = {
    "JK04": ProtocolVersion.PROTOCOL_VERSION_JK04,
    "JK02_24S": ProtocolVersion.PROTOCOL_VERSION_JK02_24S,
    "JK02_32S": ProtocolVersion.PROTOCOL_VERSION_JK02_32S,
}

JK_BMS_BLE_COMPONENT_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_JK_BMS_BLE_ID): cv.use_id(JkBmsBle),
    }
)

CONFIG_SCHEMA = cv.All(
    cv.require_esphome_version(2025, 7, 0),
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(JkBmsBle),
            cv.Required(CONF_PROTOCOL_VERSION): cv.enum(
                PROTOCOL_VERSION_OPTIONS, upper=True
            ),
            cv.Optional(
                CONF_THROTTLE, default="2s"
            ): cv.positive_time_period_milliseconds,
            cv.Optional(CONF_JSON_TEXT_SENSOR): cv.use_id(text_sensor.TextSensor),
        }
    )
    .extend(ble_client.BLE_CLIENT_SCHEMA)
    .extend(cv.polling_component_schema("5s")),
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await ble_client.register_ble_node(var, config)

    cg.add(var.set_throttle(config[CONF_THROTTLE]))
    cg.add(var.set_protocol_version(config[CONF_PROTOCOL_VERSION]))
    cg.add(var.set_name(config[CONF_ID].id))

    # JSON text sensor (reference to existing text sensor by ID)
    if CONF_JSON_TEXT_SENSOR in config:
        ts = await cg.get_variable(config[CONF_JSON_TEXT_SENSOR])
        cg.add(var.set_json_text_sensor(ts))


def _final_validate(config):
    full_cfg = fv.full_config.get()
    esp_cfg = full_cfg.get("esphome", {})
    pio_opts = esp_cfg.get("platformio_options", {})
    build_flags = pio_opts.get("build_flags", [])
    if isinstance(build_flags, str):
        build_flags = [build_flags]
    if any("-DWEB_VERSION" in flag for flag in build_flags) and CONF_JSON_TEXT_SENSOR not in config:
        raise cv.Invalid(
            "WEB_VERSION is defined but 'json_text_sensor' is not configured. "
            "Please add a 'json_text_sensor' reference to your JK BMS BLE configuration."
        )


FINAL_VALIDATE_SCHEMA = _final_validate
