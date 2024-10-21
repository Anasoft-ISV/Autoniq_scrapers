import logging
import json
from adv_dict import AdvancedDictionary


class JsonFormatter(logging.Formatter):
    """
    Formatter that outputs JSON strings after parsing the LogRecord.

    @param dict fmt_dict: Key: logging format attribute pairs. Defaults to {"message": "message"}.
    @param str time_format: time.strftime() format string. Default: "%Y-%m-%dT%H:%M:%S"
    @param str msec_format: Microsecond formatting. Appended at the end. Default: "%s.%03dZ"
    """
    def __init__(self, fmt_dict: dict = None, time_format: str = "%Y-%m-%dT%H:%M:%S", msec_format: str = "%s.%03dZ"):
        self.fmt_dict = fmt_dict if fmt_dict is not None else {"message": "message"}
        self.default_time_format = time_format
        self.default_msec_format = msec_format
        self.datefmt = None

    def usesTime(self) -> bool:
        return "asctime" in self.fmt_dict.values()

    def formatMessage(self, record) -> dict:
        return { k: v for k, v in record.__dict__.items() }

    def format(self, record) -> str:
        dict_record = self.formatMessage(record)

        dict_record['message'] = record.getMessage()
        
        if self.usesTime():
            dict_record['asctime'] = self.formatTime(record, self.datefmt)
        
        if record.exc_info:
            if not record.exc_text:
                dict_record['exc_text'] = self.formatException(record.exc_info)

        if record.stack_info:
            dict_record["stack_text"] = self.formatStack(record.stack_info)

        if not isinstance(record.args, dict):
            dict_record['args'] = { "args": record.args }

        message_dict = AdvancedDictionary.from_pathed_dict(
            { k: dict_record[v] for k, v in self.fmt_dict.items() if v in dict_record.keys() }
        ).get_value()

        return json.dumps(message_dict, default=str)