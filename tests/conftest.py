from src.schemas import CodeArtifact, SpecArtifact

GOOD_IMPL = "def add(a, b):\n    return a + b\n"
BAD_IMPL = "def add(a, b):\n    return a - b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n\ndef test_add_negative():\n    assert add(-1, 1) == 0\n"

SPEC = SpecArtifact(
    feature_name="adder",
    requirements=["add(a, b) returns the sum"],
    test_cases=["add(2, 3) == 5", "add(-1, 1) == 0"],
    interfaces="def add(a: int, b: int) -> int",
)


def code(impl, tests=TESTS, iteration=1):
    return CodeArtifact(implementation_code=impl, test_code=tests, iteration=iteration)


class ScriptedLLM:
    """llm(system, user, schema) -> schema instance, replayed from a list; records prompts."""

    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.prompts = []

    def __call__(self, system, user, schema):
        self.prompts.append(user)
        out = self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]
        return out if isinstance(out, schema) else schema.model_validate(out)
