# Cybersecurity

Test, monitor, and defend your systems without safety filters blocking real security work.

```sh
export MORSE_API_KEY=sk_morse_...
pip install -r requirements.txt
```

## Log triage

[log_triage.py](log_triage.py) reads an auth log (the last 400 lines), groups what needs attention by source, and returns each finding as JSON: severity, what happened, the line numbers that show it, and one next step.

```sh
python recipes/cybersecurity/log_triage.py                      # the sample log
python recipes/cybersecurity/log_triage.py /var/log/auth.log
```

[sample-auth.log](sample-auth.log) has a password spray, a successful login after failures followed by a download and a new user, and a blocked sudo attempt, all on documentation addresses.

## Detection rules

[detection_rule.py](detection_rule.py) turns a plain description of a behaviour into a Sigma rule, and exits non-zero if the rule is missing a required section.

```sh
python recipes/cybersecurity/detection_rule.py > rule.yml
python recipes/cybersecurity/detection_rule.py "a new systemd service created by a non-root user" > rule.yml
```

Check the rule with your own tooling (for example `sigma check rule.yml` from sigma-cli) before you deploy it.
