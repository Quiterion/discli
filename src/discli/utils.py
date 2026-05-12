import json
import re
from typing import Any

import click


def humanize_mentions(message, content: str | None = None) -> str | None:
    """Replace Discord raw-ID mention syntax with human-readable forms.

    Discord wire-format embeds mentions as numeric IDs:
        <@123>   user mention
        <@!123>  user mention (legacy nickname form)
        <@&123>  role mention
        <#123>   channel mention

    Consumers reading raw content see opaque ID strings instead of names.
    This helper substitutes each ID against the mention objects already
    populated on the discord.Message (or message-shaped object) so the
    resulting content reads as @username / @role-name / #channel-name.

    Pass `content` explicitly to substitute against a different string
    (e.g. an edit's old_content); defaults to message.content.

    Returns None unchanged if input is None.
    """
    if content is None:
        content = getattr(message, "content", None)
        if content is None:
            return None
    out = content
    for user in getattr(message, "mentions", []) or []:
        name = getattr(user, "display_name", None) or getattr(user, "name", str(user.id))
        out = re.sub(rf"<@!?{user.id}>", f"@{name}", out)
    for role in getattr(message, "role_mentions", []) or []:
        out = re.sub(rf"<@&{role.id}>", f"@{role.name}", out)
    for ch in getattr(message, "channel_mentions", []) or []:
        ch_name = getattr(ch, "name", str(ch.id))
        out = re.sub(rf"<#{ch.id}>", f"#{ch_name}", out)
    return out


def format_output(data: Any, use_json: bool = False) -> str:
    if use_json:
        return json.dumps(data, indent=2, default=str)
    return str(data)


def output(ctx: click.Context, data: Any, plain_text: str | None = None) -> None:
    """Print output respecting --json flag."""
    use_json = ctx.obj.get("use_json", False)
    if use_json:
        click.echo(format_output(data, use_json=True))
    else:
        click.echo(plain_text if plain_text is not None else format_output(data))


def resolve_channel(client, identifier: str):
    """Resolve a channel by ID or #name."""
    if identifier.startswith("#"):
        name = identifier[1:]
        for guild in client.guilds:
            for ch in guild.text_channels:
                if ch.name == name:
                    return ch
        raise click.ClickException(f"Channel not found: #{name}")
    else:
        try:
            channel = client.get_channel(int(identifier))
            if channel is None:
                raise click.ClickException(f"Channel not found: {identifier}")
            return channel
        except ValueError:
            raise click.ClickException(f"Invalid channel identifier: {identifier}")


def resolve_guild(client, identifier: str):
    """Resolve a guild/server by ID or name."""
    try:
        guild_id = int(identifier)
        guild = client.get_guild(guild_id)
        if guild:
            return guild
    except ValueError:
        pass
    for guild in client.guilds:
        if guild.name.lower() == identifier.lower():
            return guild
    raise click.ClickException(f"Server not found: {identifier}")
