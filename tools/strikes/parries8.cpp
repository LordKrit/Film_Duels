	bool Parries(Duel& d, const int def, const int line)
	{
		const gentity_t* e = Ent(d.ent[def]);
		const gentity_t* o = Ent(d.ent[1 - def]);
		if (e->s.number == 0)
		{
			d.perfect = level.time - d.blockTime[def] < 180;
			return d.grace || d.perfect || d.buttons[def] & BUTTON_BLOCK;
		}
		// a trained man parries nearly everything while his guard is good. Wear it down, surprise him, and strikes get through
		const Mind& m = MindOf(e, o);
		const float s = Skill(e), knew = Expects(m, line);
		const int guard = e->client->ps.blockPoints;
		float chance = 0.84f + 0.14f * s;
		if (guard < 55)
		{
			chance *= 0.45f + 0.55f * guard / 55.0f;
		}
		if (d.offEnt == d.ent[def] && level.time < d.off)
		{
			// he has just struck into the air. Against one who does nothing else but get out of the way he no longer
			// puts all his weight into it, and is back sooner
			chance -= (0.38f - 0.30f * s) * (1.0f - 0.85f * s * Q_min(1.0f, 1.8f * m.evades));
		}
		if (d.feinted)
		{
			chance -= 0.34f * (1.0f - 0.65f * s);                              // that is not what he was ready for
		}
		chance += 0.10f * knew - (d.power == 2 ? 0.08f * (1.0f - 0.5f * s) : d.power == 0 ? -0.02f : 0.0f);
		float perfect = 0.05f + 0.17f * s + (0.20f + 0.48f * s) * knew + ByMood(e, 0.0f, 0.13f, 0.03f, -0.03f, 0.0f) - 0.10f * d.heat * (1.0f - s)
			+ (d.power == 2 ? 0.06f + 0.06f * s : d.power == 0 ? -0.04f : 0.0f);   // a heavy one is seen from afar, a light one hardly
		if (d.tired[def] > 1)
		{
			chance -= 0.05f * d.tired[def];                                // always on the run: his feet are not where they should be
		}
		if (d.feinted)
		{
			perfect *= 0.25f;
		}
		d.perfect = Roll(perfect);
		return d.perfect || Roll(chance);
	}
