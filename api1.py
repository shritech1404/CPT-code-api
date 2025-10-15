import sqlite3
from typing import Any, Dict, List, Tuple, Optional

from flask import Flask
from flask_restful import Api, Resource
from fuzzywuzzy import fuzz


app = Flask(__name__)
app.secret_key = "shri"
api = Api(app)


def build_response(success: bool, status_code: int, data: Any, message: Optional[str] = None) -> Dict[str, Any]:
    """Create a consistent response payload for API callers."""
    return {
        "success": success,
        "status_code": status_code,
        "data": data,
        "message": message,
    }


class Code(Resource):
    """Return CPT code matches for a requested procedure description."""

    def get(self, description: str):
        response_body, status_code = self.find_by_description(description)
        return response_body, status_code

    @classmethod
    def find_by_description(cls, description: str) -> Tuple[Dict[str, Any], int]:
        normalized_description = description.strip()
        if not normalized_description:
            return build_response(False, 400, None, "Description must not be empty."), 400

        query = "SELECT * FROM cprcode WHERE cate_proc2 LIKE ?"
        like_pattern = f"%{normalized_description}%"

        with sqlite3.connect("cpt.db") as connection:
            cursor = connection.cursor()
            cursor.execute(query, (like_pattern,))
            rows = cursor.fetchall()

        results: List[Dict[str, Any]] = []
        for row in rows:
            matched_description = row[4] or ""
            score = fuzz.ratio(normalized_description, matched_description)
            results.append(
                {
                    "CategaryCode": row[1],
                    "CategoryName": row[2],
                    "CPTCode": row[3],
                    "matchedDescription": matched_description,
                    "score": float(score),
                }
            )

        if results:
            results.sort(key=lambda entry: entry["score"], reverse=True)
            return build_response(True, 200, results), 200

        return build_response(False, 404, None, "The provided procedure description did not match any records."), 404


api.add_resource(Code, "/code/<string:description>")


if __name__ == "__main__":
    app.run(port=8000, debug=True)
