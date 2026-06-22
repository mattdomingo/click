"""Tests for min_count and max_count parameters on options with multiple=True."""
import pytest

import click
from click.testing import CliRunner


def test_min_count_validation():
    """Test that min_count enforces minimum occurrences."""
    @click.command()
    @click.option("--file", multiple=True, min_count=1)
    def cmd(file):
        for f in file:
            click.echo(f)

    runner = CliRunner()
    
    # Should fail with 0 files
    result = runner.invoke(cmd, [])
    assert result.exit_code != 0
    assert "at least 1 value" in result.output.lower() or "at least 1" in result.output.lower()
    
    # Should succeed with 1 file
    result = runner.invoke(cmd, ["--file", "a.txt"])
    assert result.exit_code == 0
    assert "a.txt" in result.output
    
    # Should succeed with 2 files
    result = runner.invoke(cmd, ["--file", "a.txt", "--file", "b.txt"])
    assert result.exit_code == 0
    assert "a.txt" in result.output
    assert "b.txt" in result.output


def test_max_count_validation():
    """Test that max_count enforces maximum occurrences."""
    @click.command()
    @click.option("--file", multiple=True, max_count=3)
    def cmd(file):
        for f in file:
            click.echo(f)

    runner = CliRunner()
    
    # Should succeed with 0 files
    result = runner.invoke(cmd, [])
    assert result.exit_code == 0
    
    # Should succeed with 3 files
    result = runner.invoke(cmd, ["--file", "a.txt", "--file", "b.txt", "--file", "c.txt"])
    assert result.exit_code == 0
    
    # Should fail with 4 files
    result = runner.invoke(cmd, ["--file", "a.txt", "--file", "b.txt", "--file", "c.txt", "--file", "d.txt"])
    assert result.exit_code != 0
    assert "at most 3" in result.output.lower()


def test_min_max_count_combined():
    """Test that min_count and max_count work together."""
    @click.command()
    @click.option("--file", multiple=True, min_count=1, max_count=3)
    def cmd(file):
        for f in file:
            click.echo(f)

    runner = CliRunner()
    
    # Should fail with 0 files
    result = runner.invoke(cmd, [])
    assert result.exit_code != 0
    
    # Should succeed with 1, 2, or 3 files
    for count in [1, 2, 3]:
        args = []
        for i in range(count):
            args.extend(["--file", f"file{i}.txt"])
        result = runner.invoke(cmd, args)
        assert result.exit_code == 0, f"Failed with {count} files: {result.output}"
    
    # Should fail with 4 files
    result = runner.invoke(cmd, ["--file", "a.txt", "--file", "b.txt", "--file", "c.txt", "--file", "d.txt"])
    assert result.exit_code != 0


def test_help_text_min_max():
    """Test that help text shows count constraints."""
    @click.command()
    @click.option("--file", multiple=True, min_count=1, max_count=3, help="Input files")
    def cmd(file):
        pass

    runner = CliRunner()
    result = runner.invoke(cmd, ["--help"])
    assert result.exit_code == 0
    assert "1<=x<=3" in result.output


def test_help_text_min_only():
    """Test that help text shows minimum constraint only."""
    @click.command()
    @click.option("--file", multiple=True, min_count=2, help="Input files")
    def cmd(file):
        pass

    runner = CliRunner()
    result = runner.invoke(cmd, ["--help"])
    assert result.exit_code == 0
    assert "2<=x" in result.output


def test_help_text_max_only():
    """Test that help text shows maximum constraint only."""
    @click.command()
    @click.option("--file", multiple=True, max_count=5, help="Input files")
    def cmd(file):
        pass

    runner = CliRunner()
    result = runner.invoke(cmd, ["--help"])
    assert result.exit_code == 0
    assert "x<=5" in result.output


def test_envvar_with_max_count():
    """Test that environment variables count toward max_count."""
    @click.command()
    @click.option("--arg", multiple=True, max_count=3, envvar="MY_OPT")
    def cmd(arg):
        for a in arg:
            click.echo(a)

    runner = CliRunner()
    
    # Should fail when env var has 4 values
    result = runner.invoke(cmd, [], env={"MY_OPT": "a b c d"})
    assert result.exit_code != 0
    assert "at most 3" in result.output.lower()
    
    # Should succeed when env var has 2 values
    result = runner.invoke(cmd, [], env={"MY_OPT": "a b"})
    assert result.exit_code == 0


def test_envvar_with_min_count():
    """Test that environment variables count toward min_count."""
    @click.command()
    @click.option("--arg", multiple=True, min_count=2, max_count=5, envvar="MY_OPT")
    def cmd(arg):
        for a in arg:
            click.echo(a)

    runner = CliRunner()
    
    # Should succeed when env var has 2 values
    result = runner.invoke(cmd, [], env={"MY_OPT": "a b"})
    assert result.exit_code == 0


def test_not_multiple_raises_typeerror():
    """Test that min_count/max_count without multiple=True raises TypeError."""
    with pytest.raises(TypeError, match="only supported for options with 'multiple=True'"):
        click.Option(["-x"], multiple=False, min_count=1)
    
    with pytest.raises(TypeError, match="only supported for options with 'multiple=True'"):
        click.Option(["-x"], min_count=1)
    
    with pytest.raises(TypeError, match="only supported for options with 'multiple=True'"):
        click.Option(["-x"], max_count=3)


def test_min_count_with_required():
    """Test that min_count=1 can be combined with required=True."""
    # Should not raise at construction time
    opt = click.Option(["-x"], multiple=True, min_count=1, required=True)
    assert opt.min_count == 1
    assert opt.required is True


def test_nargs_with_min_max_count():
    """Test that nargs > 1 with multiple counts occurrences, not values."""
    @click.command()
    @click.option("--point", nargs=2, multiple=True, min_count=1, max_count=3)
    def cmd(point):
        for p in point:
            click.echo(f"{p[0]} {p[1]}")

    runner = CliRunner()
    
    # 2 invocations (within bounds)
    result = runner.invoke(cmd, ["--point", "1", "2", "--point", "3", "4"])
    assert result.exit_code == 0
    assert "1 2" in result.output
    assert "3 4" in result.output
    
    # 4 invocations (exceeds max)
    result = runner.invoke(cmd, [
        "--point", "1", "2",
        "--point", "3", "4",
        "--point", "5", "6",
        "--point", "7", "8"
    ])
    assert result.exit_code != 0
    assert "at most 3" in result.output.lower()


def test_min_count_zero():
    """Test that min_count=0 is equivalent to no minimum."""
    @click.command()
    @click.option("--file", multiple=True, min_count=0)
    def cmd(file):
        click.echo(len(file))

    runner = CliRunner()
    
    # Should succeed with 0 files
    result = runner.invoke(cmd, [])
    assert result.exit_code == 0


def test_max_count_none():
    """Test that max_count=None is equivalent to no maximum."""
    @click.command()
    @click.option("--file", multiple=True, min_count=1, max_count=None)
    def cmd(file):
        click.echo(len(file))

    runner = CliRunner()
    
    # Should succeed with many files
    args = []
    for i in range(100):
        args.extend(["--file", f"file{i}.txt"])
    result = runner.invoke(cmd, args)
    assert result.exit_code == 0


def test_multiple_true_with_min_count():
    """Test Option construction with multiple=True and min_count."""
    opt = click.Option(["-x"], multiple=True, min_count=1)
    assert opt.min_count == 1
    assert opt.max_count is None


def test_multiple_true_with_max_count():
    """Test Option construction with multiple=True and max_count."""
    opt = click.Option(["-x"], multiple=True, max_count=3)
    assert opt.min_count is None
    assert opt.max_count == 3


def test_to_info_dict():
    """Test that to_info_dict includes min_count and max_count."""
    opt = click.Option(["-x"], multiple=True, min_count=2, max_count=5)
    info = opt.to_info_dict()
    assert info["min_count"] == 2
    assert info["max_count"] == 5


def test_min_count_error_message():
    """Test that error messages are descriptive for min_count."""
    @click.command()
    @click.option("--plugin", multiple=True, min_count=2)
    def cmd(plugin):
        pass

    runner = CliRunner()
    result = runner.invoke(cmd, ["--plugin", "one"])
    assert result.exit_code != 0
    assert "at least 2 value" in result.output.lower()


def test_max_count_error_message():
    """Test that error messages are descriptive for max_count."""
    @click.command()
    @click.option("--plugin", multiple=True, max_count=2)
    def cmd(plugin):
        pass

    runner = CliRunner()
    result = runner.invoke(cmd, ["--plugin", "a", "--plugin", "b", "--plugin", "c"])
    assert result.exit_code != 0
    assert "at most 2 value" in result.output.lower()


def test_min_count_with_default():
    """Test that min_count works with default values."""
    @click.command()
    @click.option("--val", multiple=True, min_count=1, default=("a", "b"))
    def cmd(val):
        for v in val:
            click.echo(v)

    runner = CliRunner()
    
    # Default should satisfy min_count
    result = runner.invoke(cmd, [])
    assert result.exit_code == 0
    assert "a" in result.output
    assert "b" in result.output


def test_value_delivered_correctly():
    """Test that values are delivered correctly to the callback."""
    @click.command()
    @click.option("--val", multiple=True, min_count=1, max_count=3)
    def cmd(val):
        click.echo(f"Got {len(val)} values")
        for v in val:
            click.echo(v)

    runner = CliRunner()
    result = runner.invoke(cmd, ["--val", "a", "--val", "b"])
    assert result.exit_code == 0
    assert "Got 2 values" in result.output
    assert "a" in result.output
    assert "b" in result.output
