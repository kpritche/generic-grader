import unittest

import pytest

from generic_grader.file.file_presence import build
from generic_grader.utils.options import Options


@pytest.fixture()
def built_class():
    """Provide the class built by the build function."""
    return build(Options())


@pytest.fixture()
def built_instance(built_class):
    """Provide an instance of the built class."""
    return built_class(methodName="test_submitted_files_0")


def test_file_presence_build_class(built_class):
    """Test that the file presence build function returns a class."""
    assert issubclass(built_class, unittest.TestCase)


def test_file_presence_build_class_name(built_class):
    """Test that the built_class has the correct name."""
    assert built_class.__name__ == "TestFilePresence"


def test_file_presence_built_instance_type(built_instance):
    """Test that the built_class returns instances of unittest.TestCase."""
    assert isinstance(built_instance, unittest.TestCase)


def test_file_presence_instance_has_test_method(built_instance):
    """Test that instances of the built_class have test method."""
    assert hasattr(built_instance, "test_submitted_files_0")


# This will break when the test is updated to fail when no files are present.


def test_file_presence_method_none(built_instance):
    """Test the test_submitted_files method returns None."""
    assert built_instance.test_submitted_files_0() is None


# |        present | required | ignored | expected result                             |
# |---------------:|---------:|--------:|:--------------------------------------------|
# |              - |        - |       - | raises error, at least one file is required |
# |            foo |      foo |       - | pass: required file is present              |
# |            foo |      bar |       - | fail: required file is missing              |
# |      foo, foot |      foo |       - | fail: extra file matching pattern present   |
# |      foo, foot |      foo |    foot | pass: the extra file is ignored             |
# |       foo, bar | foo, bar |       - | pass: both required files are present       |
# |            bar | foo, bar |       - | fail: first required file is missing        |
# |            foo | foo, bar |       - | fail: second required file is missing       |
# |              - | foo, bar |       - | fail: both required files are missing       |
# | foo, bar, barf | foo, bar |       - | fail: an extra file is present              |
# | foo, bar, barf | foo, bar |    barf | pass: the extra file is ignored             |
#
# Consider adding a test with two extra files.
# | foo, foot, bar, barf | foo, bar |       - | fail: an extra file is present        |

cases = [
    {
        "present": (),
        "required": (),
        "ignored": (),
        # TODO: This should fail when no files are present.
        # "result": AssertionError,
        # "message": "Submissions must contain at least one file.",
        "result": "pass",
        "message": "Found all required files.",
        "doc_func_test": "Check for submission of required files.",
    },
    {
        "present": ("foo_login.py",),
        "required": ("foo*.py",),
        "ignored": (),
        "result": "pass",
        "message": "Found all required files.",
        "doc_func_test": "Check for submission of required files.",
    },
    {
        "present": ("foo_login.py",),
        "required": ("bar*.py",),
        "ignored": (),
        "result": AssertionError,
        "message": 'Cannot find any files matching the pattern "bar*.py".',
        "doc_func_test": "Check for submission of required files.",
    },
    {
        "present": ("foo_login.py", "foot_login.py"),
        "required": ("foo*.py",),
        "ignored": (),
        "result": AssertionError,
        "message": 'too many files matching the pattern "foo*.py".',
        "doc_func_test": "Check for submission of required files.",
    },
    {
        "present": ("foo_login.py", "foot_login.py"),
        "required": ("foo*.py",),
        "ignored": ("foot*.py",),
        "result": "pass",
        "message": "Found all required files.",
        "doc_func_test": "Check for submission of required files.",
    },
    {
        "present": ("foo_login.py", "bar_login.py"),
        "required": ("foo*.py", "bar*.py"),
        "ignored": (),
        "result": "pass",
        "message": "Found all required files.",
        "doc_func_test": "Check for submission of required files.",
    },
    {
        "present": ("bar_login.py",),
        "required": ("foo*.py", "bar*.py"),
        "ignored": (),
        "result": AssertionError,
        "message": 'Cannot find any files matching the pattern "foo*.py".',
        "doc_func_test": "Check for submission of required files.",
    },
    {
        "present": ("foo_login.py",),
        "required": ("foo*.py", "bar*.py"),
        "ignored": (),
        "result": AssertionError,
        "message": 'Cannot find any files matching the pattern "bar*.py".',
        "doc_func_test": "Check for submission of required files.",
    },
    # { # TODO this should have a better error message.
    #    "present": (),
    #    "required": ("foo*.py", "bar*.py"),
    #    "ignored": (),
    #    "result": AssertionError,
    #    "message": 'Cannot find files matching the patterns "foo*.py", or "bar*.py".',
    # },
    {
        "present": ("foo_login.py", "bar_login.py", "barf_login.py"),
        "required": ("foo*.py", "bar*.py"),
        "ignored": (),
        "result": AssertionError,
        "message": 'too many files matching the pattern "bar*.py".',
        "doc_func_test": "Check for submission of required files.",
    },
    {
        "present": ("foo_login.py", "bar_login.py", "barf_login.py"),
        "required": ("foo*.py", "bar*.py"),
        "ignored": ("barf*.py",),
        "result": "pass",
        "message": "Found all required files.",
        "doc_func_test": "Check for submission of required files.",
    },
    {
        "present": ("foo.py",),
        "required": ("foo*.py",),
        "ignored": (),
        "result": AssertionError,
        "message": '"foo.py" does not meet this exercise\'s file naming requirements',
        "doc_func_test": "Check for submission of required files.",
    },
    {
        # A student who renames a file shipped as powerData_template.xlsx
        # keeps the capital D the template gave them.
        "present": ("3.1.2_powerData_login.xlsx",),
        "required": ("3.1.2_powerdata*.xlsx",),
        "ignored": (),
        "result": "pass",
        "message": "Found all required files.",
        "doc_func_test": "Check for submission of required files.",
    },
    {
        # The deglobbed-name check ignores case too.
        "present": ("FOO.py",),
        "required": ("foo*.py",),
        "ignored": (),
        "result": AssertionError,
        "message": "does not meet this exercise's file naming requirements",
        "doc_func_test": "Check for submission of required files.",
    },
    {
        # Ignored files match without regard to case as well.
        "present": ("foo_login.py", "FOOT_login.py"),
        "required": ("foo*.py",),
        "ignored": ("foot*.py",),
        "result": "pass",
        "message": "Found all required files.",
        "doc_func_test": "Check for submission of required files.",
    },
    {
        # The report went in the workbook slot.  The hint has to name
        # what was actually received.
        "present": ("lab_report.pdf", "3.1.2_powerData.xlsx.xlsx"),
        "required": ("3.1.2_powerdata_*.xlsx",),
        "ignored": (),
        "result": AssertionError,
        "message": "`lab_report.pdf`",
        "doc_func_test": "Check for submission of required files.",
    },
]


@pytest.fixture(params=cases)
def case_test_method(request, fix_syspath):
    """Arrange submission directory, and parameterized test function."""
    case = request.param
    for file_name in case["present"]:
        file_path = fix_syspath / file_name
        file_path.write_text("")

    built_class = build(
        Options(
            required_files=case["required"],
            ignored_files=case["ignored"],
            weight=1,
        ),
    )
    built_instance = built_class(methodName="test_submitted_files_0")
    test_method = built_instance.test_submitted_files_0

    return case, test_method


def test_file_presence(case_test_method, capsys):
    """Test response of test_submitted_files function."""
    case, test_method = case_test_method
    if case["result"] == "pass":
        test_method()
        assert case["message"] in capsys.readouterr().out.rstrip()
        assert test_method.__score__ == test_method.__weight__
    else:
        error = case["result"]
        with pytest.raises(error) as exc_info:
            test_method()
        assert case["message"] in " ".join(str(exc_info.value).split())
        assert test_method.__score__ == 0
    assert test_method.__doc__ == case["doc_func_test"]


def test_missing_file_hint_names_received_files_and_mistakes(fix_syspath):
    """The missing-file hint lists what arrived and the usual causes."""

    (fix_syspath / "lab_report.pdf").write_text("")
    (fix_syspath / "3.1.2_powerData.xlsx.xlsx").write_text("")

    built_class = build(
        Options(required_files=("3.1.2_powerdata_*.xlsx",), weight=1)
    )
    built_instance = built_class(methodName="test_submitted_files_0")
    test_method = built_instance.test_submitted_files_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = " ".join(str(exc_info.value).split())
    assert 'matching the pattern "3.1.2_powerdata_*.xlsx"' in message
    assert "`lab_report.pdf`" in message
    assert "`3.1.2_powerData.xlsx.xlsx`" in message
    assert "for a different assignment" in message
    assert "report" in message
    assert ".xlsx.xlsx" in message
    assert test_method.__score__ == 0


@pytest.mark.parametrize(
    "present",
    [
        pytest.param((), id="missing"),
        pytest.param(("foo_a.py", "foo_b.py"), id="too many"),
        pytest.param(("foo_.py",), id="no login"),
    ],
)
def test_presence_failure_carries_the_assignment_hint(fix_syspath, present):
    """The option's hint follows the reason the file was not accepted."""

    for file_name in present:
        (fix_syspath / file_name).write_text("")

    built_class = build(
        Options(
            required_files=("foo_*.py",),
            weight=1,
            hint="Name your file foo_<login>.py.",
        )
    )
    built_instance = built_class(methodName="test_submitted_files_0")
    test_method = built_instance.test_submitted_files_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = " ".join(str(exc_info.value).split())
    assert message.endswith("Name your file foo_<login>.py.")
    assert test_method.__score__ == 0
