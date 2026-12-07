from flask import jsonify


def success(data, data_mode="sample", **meta):
    payload = {
        "ok": True,
        "data": data,
        "meta": {"data_mode": data_mode, **meta},
    }
    return jsonify(payload)


def error(status_code, code, message):
    payload = {
        "ok": False,
        "error": {
            "code": code,
            "message": message,
        },
    }
    return jsonify(payload), status_code
