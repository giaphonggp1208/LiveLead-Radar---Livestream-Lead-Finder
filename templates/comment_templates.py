"""Professional value-first interaction templates.

These are intentionally not hard-sell messages. The goal is to open useful
conversations around events, speakers, companies, and communities.
"""

COMMENT_TEMPLATES = {
    "Charity": {
        "pre_event_comment": (
            "Looking forward to this session. I'm especially interested in how "
            "AI and event-based engagement can help nonprofit teams improve "
            "donor discovery, retention, and long-term trust."
        ),
        "live_event_comment": (
            "Great point on donor engagement. In many nonprofit campaigns, the "
            "challenge is not only raising funds but maintaining trust after "
            "the donation. Do you think AI-powered follow-up and transparent "
            "reporting can improve donor retention?"
        ),
        "post_event_comment": (
            "Valuable discussion. One takeaway for me is that event "
            "conversations can continue creating value after the summit through "
            "speaker follow-ups, attendee insights, and partnership discovery."
        ),
        "follow_up_dm": (
            "Hi [Name], I saw your interest in donor engagement and nonprofit "
            "fundraising around [Event Name]. I'm exploring how event-based "
            "interaction can help nonprofit teams identify better partnership "
            "and donor opportunities. Happy to connect."
        ),
    },
    "Nonprofit": {
        "pre_event_comment": (
            "Looking forward to this session. I'm especially interested in how "
            "AI and event-based engagement can help nonprofit teams improve "
            "donor discovery, retention, and long-term trust."
        ),
        "live_event_comment": (
            "Great point on donor engagement. In many nonprofit campaigns, the "
            "challenge is not only raising funds but maintaining trust after "
            "the donation. Do you think AI-powered follow-up and transparent "
            "reporting can improve donor retention?"
        ),
        "post_event_comment": (
            "Valuable discussion. One takeaway for me is that event "
            "conversations can continue creating value after the summit through "
            "speaker follow-ups, attendee insights, and partnership discovery."
        ),
        "follow_up_dm": (
            "Hi [Name], I saw your interest in donor engagement and nonprofit "
            "fundraising around [Event Name]. I'm exploring how event-based "
            "interaction can help nonprofit teams identify better partnership "
            "and donor opportunities. Happy to connect."
        ),
    },
    "Tokenization": {
        "pre_event_comment": (
            "Looking forward to this discussion on RWA tokenization. I'm "
            "especially curious about the bridge between asset managers, "
            "compliance teams, and blockchain infrastructure providers."
        ),
        "live_event_comment": (
            "Interesting point on institutional adoption. Beyond the technology, "
            "do you think the biggest bottleneck is compliance, liquidity, "
            "distribution, or trust between TradFi and Web3 partners?"
        ),
        "post_event_comment": (
            "Great discussion. One key takeaway is that RWA tokenization is not "
            "only a technology challenge, but also a partnership, compliance, "
            "and distribution challenge."
        ),
        "follow_up_dm": (
            "Hi [Name], I saw your interest in RWA tokenization and "
            "institutional adoption around [Event Name]. I'm exploring how "
            "event-based engagement can help connect asset managers, fintech "
            "teams, and infrastructure partners more effectively. Happy to "
            "connect."
        ),
    },
    "Web3 Finance": {
        "pre_event_comment": (
            "Looking forward to this discussion on RWA tokenization. I'm "
            "especially curious about the bridge between asset managers, "
            "compliance teams, and blockchain infrastructure providers."
        ),
        "live_event_comment": (
            "Interesting point on institutional adoption. Beyond the technology, "
            "do you think the biggest bottleneck is compliance, liquidity, "
            "distribution, or trust between TradFi and Web3 partners?"
        ),
        "post_event_comment": (
            "Great discussion. One key takeaway is that RWA tokenization is not "
            "only a technology challenge, but also a partnership, compliance, "
            "and distribution challenge."
        ),
        "follow_up_dm": (
            "Hi [Name], I saw your interest in RWA tokenization and "
            "institutional adoption around [Event Name]. I'm exploring how "
            "event-based engagement can help connect asset managers, fintech "
            "teams, and infrastructure partners more effectively. Happy to "
            "connect."
        ),
    },
    "Headhunt": {
        "pre_event_comment": (
            "Looking forward to this session. I'm especially interested in how "
            "AI is changing sourcing, screening, and trust between recruiters, "
            "hiring managers, and candidates."
        ),
        "live_event_comment": (
            "Great point on talent acquisition. For recruiters and headhunters, "
            "do you think the bigger opportunity with AI is faster sourcing, "
            "better candidate matching, or stronger relationship follow-up?"
        ),
        "post_event_comment": (
            "Valuable discussion. One takeaway for me is that recruitment is "
            "not only about finding candidates faster, but also about building "
            "trust with the right talent and hiring teams over time."
        ),
        "follow_up_dm": (
            "Hi [Name], I saw your interest in AI and talent acquisition around "
            "[Event Name]. I'm exploring how event-based engagement can help "
            "recruiters and headhunters identify warmer business conversations "
            "with hiring teams and talent communities. Happy to connect."
        ),
    },
    "HR Tech": {
        "pre_event_comment": (
            "Looking forward to this session. I'm especially interested in how "
            "AI is changing sourcing, screening, and trust between recruiters, "
            "hiring managers, and candidates."
        ),
        "live_event_comment": (
            "Great point on talent acquisition. For recruiters and headhunters, "
            "do you think the bigger opportunity with AI is faster sourcing, "
            "better candidate matching, or stronger relationship follow-up?"
        ),
        "post_event_comment": (
            "Valuable discussion. One takeaway for me is that recruitment is "
            "not only about finding candidates faster, but also about building "
            "trust with the right talent and hiring teams over time."
        ),
        "follow_up_dm": (
            "Hi [Name], I saw your interest in AI and talent acquisition around "
            "[Event Name]. I'm exploring how event-based engagement can help "
            "recruiters and headhunters identify warmer business conversations "
            "with hiring teams and talent communities. Happy to connect."
        ),
    },
}


GENERIC_TEMPLATE = {
    "pre_event_comment": (
        "Looking forward to this session on [Topic]. I'm especially interested "
        "in the practical challenges teams are seeing and where partnerships can "
        "create measurable value."
    ),
    "live_event_comment": (
        "Great point. From your perspective, what is the most important gap for "
        "teams working on [Topic] right now: awareness, trust, implementation, "
        "or finding the right partners?"
    ),
    "post_event_comment": (
        "Valuable discussion. One takeaway for me is that events like this can "
        "continue creating value through thoughtful follow-up, shared insights, "
        "and relevant partner discovery."
    ),
    "follow_up_dm": (
        "Hi [Name], I saw your interest in [Topic] around [Event Name]. I'm "
        "exploring how event-based interaction can help identify relevant "
        "partnership and customer opportunities. Happy to connect."
    ),
}
