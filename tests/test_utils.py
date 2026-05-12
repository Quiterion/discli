import json
from types import SimpleNamespace

from discli.utils import format_output, humanize_mentions


def test_format_output_plain():
    result = format_output("hello world", use_json=False)
    assert result == "hello world"


def test_format_output_json_dict():
    data = {"key": "value"}
    result = format_output(data, use_json=True)
    assert json.loads(result) == data


def test_format_output_json_list():
    data = [{"id": 1}, {"id": 2}]
    result = format_output(data, use_json=True)
    assert json.loads(result) == data


# ── humanize_mentions ─────────────────────────────────────────────────────


def _msg(content, mentions=(), role_mentions=(), channel_mentions=()):
    """Build a duck-typed message-like object for testing."""
    return SimpleNamespace(
        content=content,
        mentions=list(mentions),
        role_mentions=list(role_mentions),
        channel_mentions=list(channel_mentions),
    )


def _user(uid, name, display_name=None):
    return SimpleNamespace(id=uid, name=name, display_name=display_name or name)


def _role(rid, name):
    return SimpleNamespace(id=rid, name=name)


def _ch(cid, name):
    return SimpleNamespace(id=cid, name=name)


def test_humanize_mentions_user_basic():
    msg = _msg("<@123> hi", mentions=[_user(123, "alice")])
    assert humanize_mentions(msg) == "@alice hi"


def test_humanize_mentions_user_legacy_nickname_form():
    # <@!123> is the same person as <@123> (legacy nickname-render form)
    msg = _msg("hey <@!123>", mentions=[_user(123, "alice")])
    assert humanize_mentions(msg) == "hey @alice"


def test_humanize_mentions_uses_display_name():
    msg = _msg("<@123>", mentions=[_user(123, "alice", display_name="Alice From Marketing")])
    assert humanize_mentions(msg) == "@Alice From Marketing"


def test_humanize_mentions_role():
    msg = _msg("<@&999> heads up", role_mentions=[_role(999, "ops")])
    assert humanize_mentions(msg) == "@ops heads up"


def test_humanize_mentions_channel():
    msg = _msg("see <#42>", channel_mentions=[_ch(42, "general")])
    assert humanize_mentions(msg) == "see #general"


def test_humanize_mentions_mixed():
    msg = _msg(
        "<@123> please ping <@&999> in <#42>",
        mentions=[_user(123, "alice")],
        role_mentions=[_role(999, "ops")],
        channel_mentions=[_ch(42, "general")],
    )
    assert humanize_mentions(msg) == "@alice please ping @ops in #general"


def test_humanize_mentions_unknown_id_unchanged():
    # Mention for an id not in any mentions list is left alone (defensive)
    msg = _msg("hi <@999>", mentions=[_user(123, "alice")])
    assert humanize_mentions(msg) == "hi <@999>"


def test_humanize_mentions_no_mentions_no_change():
    msg = _msg("plain text", mentions=[], role_mentions=[], channel_mentions=[])
    assert humanize_mentions(msg) == "plain text"


def test_humanize_mentions_explicit_content_override():
    # For old_content on an edit, we want to substitute the OLD content
    # against the (current) message's mention objects. This is a best-
    # effort approximation — the old content's mention set may differ —
    # but accepting an explicit content arg lets the caller control it.
    msg = _msg("new", mentions=[_user(123, "alice")])
    assert humanize_mentions(msg, content="<@123> old") == "@alice old"


def test_humanize_mentions_none_returns_none():
    msg = _msg(None)
    assert humanize_mentions(msg) is None


def test_humanize_mentions_empty_string():
    msg = _msg("")
    assert humanize_mentions(msg) == ""


def test_humanize_mentions_repeat_mention():
    msg = _msg("<@123> and <@123> again", mentions=[_user(123, "alice")])
    assert humanize_mentions(msg) == "@alice and @alice again"
