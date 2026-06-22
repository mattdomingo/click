import click
from click.core import Command
from click.core import Group
from click.shell_completion import ShellComplete


def _get_words(cli, args, incomplete):
    comp = ShellComplete(cli, {}, cli.name, "_CLICK_COMPLETE")
    return [c.value for c in comp.get_completions(args, incomplete)]


class TestAliasInvocation:
    def test_invoke_canonical_name(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g", "gen"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["generate"])
        assert not result.exception
        assert result.output == "Generated!\n"

    def test_invoke_short_alias(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g", "gen"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["g"])
        assert not result.exception
        assert result.output == "Generated!\n"

    def test_invoke_long_alias(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g", "gen"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["gen"])
        assert not result.exception
        assert result.output == "Generated!\n"

    def test_alias_with_arguments(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g"])
        @click.argument("name")
        def generate(name):
            click.echo(f"Generated {name}!")

        result = runner.invoke(cli, ["g", "foo"])
        assert not result.exception
        assert result.output == "Generated foo!\n"

    def test_alias_with_options(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g"])
        @click.option("--count", default=1)
        def generate(count):
            click.echo(f"Count: {count}")

        result = runner.invoke(cli, ["g", "--count", "5"])
        assert not result.exception
        assert result.output == "Count: 5\n"


class TestInvokedSubcommandResolution:
    def test_invoked_subcommand_resolves_to_canonical_from_alias(self, runner):
        @click.group()
        @click.pass_context
        def cli(ctx):
            if ctx.invoked_subcommand:
                click.echo(f"Invoking: {ctx.invoked_subcommand}")

        @cli.command(aliases=["g", "gen"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["g"])
        assert not result.exception
        assert "Invoking: generate\n" in result.output
        assert "Generated!\n" in result.output

    def test_invoked_subcommand_resolves_to_canonical_from_second_alias(self, runner):
        @click.group()
        @click.pass_context
        def cli(ctx):
            if ctx.invoked_subcommand:
                click.echo(f"Invoking: {ctx.invoked_subcommand}")

        @cli.command(aliases=["g", "gen"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["gen"])
        assert not result.exception
        assert "Invoking: generate\n" in result.output

    def test_invoked_subcommand_canonical_when_using_canonical_name(self, runner):
        @click.group()
        @click.pass_context
        def cli(ctx):
            if ctx.invoked_subcommand:
                click.echo(f"Invoking: {ctx.invoked_subcommand}")

        @cli.command(aliases=["g", "gen"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["generate"])
        assert not result.exception
        assert "Invoking: generate\n" in result.output


class TestHelpOutput:
    def test_group_help_lists_aliases(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g", "gen"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["--help"])
        assert not result.exception
        assert "generate" in result.output
        assert "g" in result.output
        assert "gen" in result.output

    def test_alias_help_shows_command_help(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g"], help="Generate something.")
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["g", "--help"])
        assert not result.exception
        assert "Generate something." in result.output


class TestShellCompletion:
    def test_completion_offers_aliases(self):
        cli = Group(
            "cli",
            commands=[Command("generate", aliases=["g", "gen"])],
        )
        words = _get_words(cli, [], "")
        assert "generate" in words
        assert "g" in words
        assert "gen" in words

    def test_completion_prefix_matches_alias(self):
        cli = Group(
            "cli",
            commands=[Command("generate", aliases=["g", "gen"])],
        )
        words = _get_words(cli, [], "ge")
        assert "generate" in words
        assert "gen" in words
        assert "g" not in words


class TestDidYouMean:
    def test_misspelling_suggests_alias(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g", "gen"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["gne"])
        assert result.exit_code != 0
        assert "gen" in result.output or "generate" in result.output


class TestToInfoDict:
    def test_command_info_dict_includes_aliases(self):
        cmd = Command("generate", aliases=["g", "gen"])
        ctx = click.Context(cmd)
        info = cmd.to_info_dict(ctx)
        assert info["aliases"] == ["g", "gen"]

    def test_command_no_aliases_info_dict(self):
        cmd = Command("generate")
        ctx = click.Context(cmd)
        info = cmd.to_info_dict(ctx)
        assert info["aliases"] == []

    def test_group_info_dict_deduplicates_commands(self):
        gen_cmd = Command("generate", aliases=["g", "gen"])
        cli = Group("cli", commands=[gen_cmd])
        ctx = click.Context(cli)
        info = cli.to_info_dict(ctx)
        assert "generate" in info["commands"]
        assert "g" not in info["commands"]
        assert "gen" not in info["commands"]
        assert len(info["commands"]) == 1

    def test_group_info_dict_command_contains_aliases(self):
        gen_cmd = Command("generate", aliases=["g", "gen"])
        cli = Group("cli", commands=[gen_cmd])
        ctx = click.Context(cli)
        info = cli.to_info_dict(ctx)
        assert info["commands"]["generate"]["aliases"] == ["g", "gen"]

    def test_group_info_dict_multiple_commands_with_aliases(self):
        gen_cmd = Command("generate", aliases=["g", "gen"])
        build_cmd = Command("build", aliases=["b"])
        cli = Group("cli", commands=[gen_cmd, build_cmd])
        ctx = click.Context(cli)
        info = cli.to_info_dict(ctx)
        assert set(info["commands"].keys()) == {"generate", "build"}
        assert info["commands"]["generate"]["aliases"] == ["g", "gen"]
        assert info["commands"]["build"]["aliases"] == ["b"]


class TestRegistration:
    def test_decorator_registers_aliases(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g", "gen"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["g"])
        assert not result.exception
        assert result.output == "Generated!\n"

    def test_add_command_registers_aliases(self, runner):
        @click.group()
        def cli():
            pass

        gen_cmd = click.Command("generate", aliases=["g", "gen"], callback=lambda: click.echo("Generated!"))
        cli.add_command(gen_cmd)

        result = runner.invoke(cli, ["gen"])
        assert not result.exception
        assert result.output == "Generated!\n"

    def test_add_command_with_name_override(self, runner):
        @click.group()
        def cli():
            pass

        gen_cmd = click.Command("original", aliases=["g", "gen"], callback=lambda: click.echo("Generated!"))
        cli.add_command(gen_cmd, "generate")

        result = runner.invoke(cli, ["g"])
        assert not result.exception
        assert result.output == "Generated!\n"


class TestDefaultAliases:
    def test_command_default_aliases_empty(self):
        cmd = Command("test")
        assert cmd.aliases == []

    def test_command_aliases_is_sequence(self):
        cmd = Command("test", aliases=["a", "b"])
        assert cmd.aliases == ["a", "b"]

    def test_decorator_default_aliases_empty(self):
        @click.command()
        def cli():
            pass

        assert cli.aliases == []


class TestTokenNormalization:
    def test_alias_lookup_with_token_normalize_func(self, runner):
        @click.group(context_settings=dict(token_normalize_func=str.lower))
        def cli():
            pass

        @cli.command(aliases=["G", "GEN"])
        def generate():
            click.echo("Generated!")

        result = runner.invoke(cli, ["g"])
        assert not result.exception
        assert result.output == "Generated!\n"

    def test_aliases_stored_raw(self):
        cmd = Command("generate", aliases=["G", "GEN"])
        assert cmd.aliases == ["G", "GEN"]


class TestMultipleCommandsWithAliases:
    def test_multiple_commands_different_aliases(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command(aliases=["g"])
        def generate():
            click.echo("Generated!")

        @cli.command(aliases=["b"])
        def build():
            click.echo("Built!")

        result_g = runner.invoke(cli, ["g"])
        assert not result_g.exception
        assert result_g.output == "Generated!\n"

        result_b = runner.invoke(cli, ["b"])
        assert not result_b.exception
        assert result_b.output == "Built!\n"

    def test_alias_does_not_shadow_other_command(self, runner):
        @click.group()
        @click.pass_context
        def cli(ctx):
            pass

        @cli.command(aliases=["x"])
        def alpha():
            click.echo("alpha")

        @cli.command()
        def beta():
            click.echo("beta")

        result = runner.invoke(cli, ["beta"])
        assert not result.exception
        assert result.output == "beta\n"


class TestNoRetroactiveRegistration:
    def test_aliases_added_after_registration_not_reflected(self, runner):
        @click.group()
        def cli():
            pass

        gen_cmd = click.Command("generate", callback=lambda: click.echo("Generated!"))
        cli.add_command(gen_cmd)
        gen_cmd.aliases = ["g"]

        result = runner.invoke(cli, ["g"])
        assert result.exit_code != 0
