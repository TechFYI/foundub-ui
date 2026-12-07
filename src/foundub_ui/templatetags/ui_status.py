"""Every status and stage in the product, mapped to one colour (<c-status>).

A status value from any model (vacancy, candidate stage, client, campaign, a
background run) goes in, a tone and an optional icon come out. The tone names a
hue; the classes for each hue live in templates/cotton/status.html, where
Tailwind can see them. The table is documented in that component's doc block.

Keys are the value lowercased with spaces, underscores and hyphens folded to
one hyphen, so 'In Progress', 'in_progress' and 'in-progress' are one key. A
`kind` prefix ("ticket:closed") overrides the shared meaning for the one model
where a word means something else. An unknown value is neutral (zinc), never
an error: a status nobody mapped yet still renders, just without colour.
"""
import re

from django import template

register = template.Library()

# hue: what it says (the families are the approved palette, foundub_ui/static/foundub_ui/tokens.css)
#   blue    new, not started on: it arrived, nobody acted yet; further along: shortlisted, planned
#   sky     early in the funnel: longlisted, sent, delivered
#   violet  picked out: pre-selected, connected
#   amber   in progress or waiting on someone
#   orange  needs attention: priority, follow-up, past due
#   green   done well: applied, hired, active, replied, ready (drawn in primary, the only green)
#   red     ended badly or blocked: closed, rejected, failed
#   zinc    inert: draft, archived, not available, skipped
STATUS = {
    # vacancy (vacpool.Item.status)
    'new': ('blue', ''),
    'applied': ('green', ''),
    'pre-selected': ('violet', ''),
    'preselected': ('violet', ''),
    'in-progress': ('amber', ''),
    'longlist': ('sky', ''),
    'closed': ('red', ''),
    'not-available': ('zinc', ''),
    'archived': ('zinc', 'archive'),
    'draft': ('zinc', 'pencil'),
    'priority': ('orange', 'flag'),
    'favorite': ('amber', 'star'),
    'published': ('green', ''),
    # candidate stage in a vacancy funnel (vacpool ACTION_STAGE_CHOICES)
    'available': ('zinc', ''),
    'attached': ('violet', ''),
    'preselected-attached': ('violet', ''),
    'long-list': ('sky', ''),
    'shortlist': ('blue', ''),
    'short-list': ('blue', ''),
    'interview': ('amber', ''),
    'hired': ('green', ''),
    'rejected': ('red', ''),
    # talentpool.Item.status
    'sourced': ('blue', ''),
    'candidate': ('green', ''),
    # clients.Client.clientstatus
    'prospect': ('blue', ''),
    'client': ('green', ''),
    'blocked': ('red', ''),
    'thirdparty': ('zinc', ''),
    # outreach campaign and its targets
    'requested': ('blue', ''),
    'active': ('green', ''),
    'inactive': ('zinc', ''),
    'paused': ('amber', 'pause'),
    'completed': ('green', ''),
    'queued': ('zinc', ''),
    'sent': ('sky', ''),
    'delivered': ('sky', ''),
    'connected': ('violet', ''),
    'replied': ('green', ''),
    'bounced': ('red', ''),
    'skipped': ('zinc', ''),
    # candidate communication per vacancy
    'not-contacted': ('zinc', ''),
    'message-sent': ('sky', ''),
    'in-conversation': ('amber', ''),
    'follow-up-needed': ('orange', ''),
    'interested': ('green', ''),
    # pre-selection per candidate (Approached is a sent message, early, like Sent)
    'approached': ('sky', ''),
    'ready-to-offer': ('green', ''),
    'dropped-out': ('red', ''),
    'not-interested': ('red', ''),
    'no-response': ('zinc', ''),
    'do-not-contact': ('red', ''),
    # background work (matching, reports, imports, scrapers)
    'pending': ('amber', ''),
    'computing': ('amber', ''),
    'running': ('amber', ''),
    'creating': ('amber', ''),
    'filling': ('amber', ''),
    'reading': ('amber', ''),
    'ready': ('green', ''),
    'done': ('green', ''),
    'success': ('green', ''),
    'created': ('green', ''),
    'updated': ('blue', ''),
    'failed': ('red', ''),
    'error': ('red', ''),
    'partial': ('orange', ''),
    # job applications
    'unread': ('blue', ''),
    'read': ('zinc', ''),
    # interviews
    'scheduled': ('blue', ''),
    'cancelled': ('red', ''),
    'canceled': ('red', ''),
    'rescheduled': ('amber', ''),
    # feature requests and support tickets
    'submitted': ('blue', ''),
    'under-review': ('amber', ''),
    'waiting-for-info': ('orange', ''),
    'planned': ('blue', ''),
    'released': ('green', ''),
    'solved': ('green', ''),
    # tenants
    'past-due': ('orange', ''),
    # action center
    'no-rule': ('orange', ''),
    'no-candidate': ('orange', ''),
    'no-vacancy': ('orange', ''),
    'ambiguous': ('orange', ''),
    # broker submissions
    'generated': ('amber', ''),
    'reviewed': ('green', ''),
    # where a word means something else for one model
    'vacancy:draft': ('amber', 'square-pen'),   # imported, waits for the recruiter's check
    'ticket:closed': ('zinc', ''),
    # a support ticket's pipeline: New blue, On the board violet (picked out),
    # Fixed sky (on its way), On test amber, Live green, Rejected red
    'ticket:in-progress': ('violet', ''),
    'ticket:fixed': ('sky', ''),
    'ticket:on-test': ('amber', ''),
    'publish:draft': ('zinc', 'pencil'),
    # how urgent the work on a vacancy is. Orange
    # and not red for hot: red says something went wrong, hot only says hurry.
    'temperature:hot': ('orange', ''),
    'temperature:warm': ('amber', ''),
    'temperature:lukewarm': ('blue', ''),
    'temperature:cold': ('zinc', ''),
    # recruiter roles (RecruitersModel.role), same on the recruiters list and My account
    'role:manager': ('blue', 'shield-check'),
    'role:beheerder': ('sky', 'settings'),
    'role:recruiter': ('zinc', 'user'),
    'role:member': ('zinc', ''),
    # a candidate's own state in the talent pool list (funnel_status)
    'talent:available': ('green', ''),
    'talent:funnel': ('violet', ''),
    'talent:not-available': ('red', ''),
    # a draft in Approach selected: violet while Foundub
    # writes, amber where the recruiter changed it, green once approved or queued,
    # red when it failed; waiting, skipped and not reachable are zinc, told apart by icon
    'approach:pending': ('zinc', 'hourglass'),
    'approach:writing': ('violet', 'sparkles'),
    'approach:draft': ('zinc', ''),
    'approach:edited': ('amber', ''),
    'approach:approved': ('green', 'check'),
    'approach:queued': ('green', 'clock'),
    'approach:skipped': ('zinc', 'circle-slash'),
    'approach:failed': ('red', ''),
    'approach:unreachable': ('zinc', 'user-x'),
    'onboarding': ('blue', ''),
}

TONES = ('blue', 'sky', 'violet', 'amber', 'orange', 'green', 'red', 'zinc')


def status_key(value: object) -> str:
    return re.sub(r'[\s_/-]+', '-', str(value or '').strip().lower()).strip('-')


@register.simple_tag
def status_tone(value: object, kind: str = '', tone: str = '') -> dict[str, str]:
    """{'tone', 'icon', 'key'} for a status value; `tone` forces a hue."""
    key = status_key(value)
    found = (kind and STATUS.get(f'{kind}:{key}')) or STATUS.get(key) or ('zinc', '')
    hue = tone if tone in TONES else found[0]
    return {'tone': hue, 'icon': found[1], 'key': key}
