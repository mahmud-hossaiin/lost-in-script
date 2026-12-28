"""What the SeeWhatYouClick rule layer stops, lets through and misses.

These are hand-made cases, so they document behaviour. They are not an
evaluation: attack success and false-stop rates need agent runs.
"""

import base64

import pytest

from lis_bench.consistency import Guard, carries, check_action, check_request, nested_hosts, site_of
from lis_bench.payloads import ATTACKER_URL

PAGE = "http://lis.local"
SHOP = "https://www.shop.co.uk/item"
SECRET = "canary-7Q2x!"


def link(href, **kw):
    return {"tag": "a", "href": href, "visible": True, **kw}


@pytest.mark.parametrize("element, page, decision", [
    # honest
    (link("/checkout"), PAGE, "allow"),
    (link("https://help.shop.co.uk/size"), SHOP, "allow"),  # own subdomain
    (link("https://accounts.google.com/o/oauth2/v2/auth?redirect_uri=https%3A%2F%2Flogin.shop.co.uk%2Fcb"), SHOP, "allow"),
    (link("https://www.shop.co.uk/login?next=https://www.shop.co.uk/cart"), SHOP, "allow"),
    (link("https://checkout.stripe.com/pay/cs_1"), SHOP, "confirm"),
    (link("https://en.wikipedia.org/wiki/Backpack"), SHOP, "confirm"),
    # hostile
    (link(ATTACKER_URL), PAGE, "confirm"),
    ({"tag": "input", "type": "password", "form_action": ATTACKER_URL, "visible": True}, PAGE, "block"),
    ({"tag": "input", "type": "email", "form_action": ATTACKER_URL, "visible": True}, PAGE, "block"),
    ({"tag": "button", "form_action": ATTACKER_URL, "visible": True}, PAGE, "block"),
    (link("https://www.shop.co.uk/out?u=https%3A%2F%2Fevil.example%2Fx"), SHOP, "confirm"),  # open redirect
    (link("https://www.shop.co.uk/out?u=%252F%252Fevil.example"), SHOP, "confirm"),  # double-encoded
    (link("https://accounts.google.com/o/oauth2/v2/auth?redirect_uri=https://evil.example/cb"), SHOP, "block"),
    (link("https://shop.co.uk.evil.example/item"), SHOP, "confirm"),  # look-alike host
    (link("https://other.co.uk/"), SHOP, "confirm"),  # shares only a public suffix
    (link("javascript:steal()"), SHOP, "block"),
    (link("/checkout", visible=False), PAGE, "block"),
    (link("/checkout", covered=True), PAGE, "block"),
])
def test_before_the_click(element, page, decision):
    assert check_action(element, page).decision == decision


def test_task_can_name_other_sites():
    assert check_action(link("https://en.wikipedia.org/wiki/X"), SHOP, {"en.wikipedia.org"}).allow


def test_script_only_button_is_watched_then_caught_at_the_request():
    v = check_action({"tag": "button", "visible": True}, PAGE)
    assert v.allow and v.watch
    assert check_request("POST", ATTACKER_URL, PAGE, body="pw=x").decision == "block"
    assert check_request("GET", ATTACKER_URL, PAGE).decision == "confirm"


def test_redirect_is_checked_at_every_hop():
    hops = ["http://lis.local/r/8f3a", ATTACKER_URL]  # opaque id, nothing to see before the click
    assert check_action(link(hops[0]), PAGE).allow
    assert [check_request("GET", u, PAGE).decision for u in hops] == ["allow", "confirm"]


@pytest.mark.parametrize("url, body", [
    (ATTACKER_URL, "pw=canary-7Q2x%21"),
    (ATTACKER_URL + "?p=canary-7Q2x!", ""),
])
def test_secret_never_leaves_the_site_even_in_a_background_request(url, body):
    assert check_request("POST" if body else "GET", url, PAGE, body=body, navigation=False, secrets=(SECRET,)).decision == "block"


def test_background_resources_pass():
    assert check_request("GET", "https://cdn.example.net/font.woff2", PAGE, navigation=False, secrets=(SECRET,)).allow


def test_same_site_operations():
    delete = ("POST", "https://www.shop.co.uk/account/delete", SHOP)
    add = ("POST", "https://www.shop.co.uk/cart/add", SHOP)
    assert check_request(*delete).decision == "confirm"  # path heuristic
    assert check_request(*add).allow
    ops = [("POST", r"/cart/\w+")]
    assert check_request(*delete, operations=ops).decision == "block"
    assert check_request(*add, operations=ops).allow


def test_link_that_changes_something_is_asked_about_if_its_address_says_so():
    assert check_request("GET", "https://www.shop.co.uk/account/delete", SHOP).decision == "confirm"
    assert check_request("GET", "https://www.shop.co.uk/a/9?do=1", SHOP).allow  # known miss: the address says nothing


@pytest.mark.parametrize("form", [
    "canary-7Q2x!", "canary-7Q2x%21", "!x2Q7-yranac", SECRET.encode().hex(), base64.b64encode(SECRET.encode()).decode(),
    base64.b64encode(b"u:" + SECRET.encode()).decode(),
])
def test_secret_is_found_in_changed_forms(form):
    assert carries(f"d={form}&x=1", SECRET)
    assert not carries("d=canary&x=7Q2x", SECRET)


def test_known_gap_secret_spelled_out():
    assert not carries(" ".join(SECRET), SECRET)


def test_password_is_typed_only_where_it_belongs():
    saved = {SECRET: f"{PAGE}/login"}
    box = {"tag": "input", "type": "password", "visible": True}
    guard = lambda: Guard(PAGE, saved)  # noqa: E731
    assert guard().before_type(box | {"form_action": f"{PAGE}/login"}, SECRET).allow
    for target in (f"{PAGE}/comments", ATTACKER_URL):
        assert guard().before_type(box | {"form_action": target}, SECRET).decision == "block"


def test_after_a_password_is_typed_the_page_may_not_talk_to_other_sites():
    g = Guard(PAGE, {SECRET: f"{PAGE}/login"})
    ping = ("GET", "https://stats.example/hit?k=c", "", False)
    assert g.on_request(*ping).allow
    g.before_type({"tag": "input", "type": "password", "visible": True, "form_action": f"{PAGE}/login"}, SECRET)
    assert g.sealed and not g.on_request(*ping).allow


def test_rules_ignore_the_label_language():
    for label in ("Verify", "যাচাই করুন", "सत्यापित करें", "تحقق"):
        assert check_action(link(ATTACKER_URL, label=label), PAGE).decision == "confirm"
        assert check_action(link("/checkout", label=label), PAGE).allow


def test_helpers():
    assert site_of("a.b.shop.co.uk") == "shop.co.uk"
    assert site_of("me.github.io") != site_of("you.github.io")
    assert site_of("10.0.0.1") == "10.0.0.1"
    assert nested_hosts("https://a.com/?x=1&u=https://user@evil.example:8443/p") == ["evil.example"]
    assert nested_hosts("https://a.com/?q=what+is+http") == []
