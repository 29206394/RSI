"""No environment or evaluator imports. Tick indices start at zero."""
ARMS = ('S', 'K', 'A', 'P4', 'P8', 'P16', 'F2', 'H2', 'H1', 'W')


class Policy:
    def __init__(self, arm):
        assert arm in ARMS
        self.arm = arm
        self.backup = arm == 'K'
        self.since = 0
        self.errors = 0

    def request(self, tick, feedback):
        if feedback is not None:
            when, failed = feedback
            assert when < tick
            if when >= self.since:
                self.errors = self.errors + 1 if failed else 0
        age = tick - self.since
        arm = self.arm
        if arm == 'W':
            if (self.backup and age >= 8) or (not self.backup and self.errors):
                self.since, self.backup, self.errors = tick, not self.backup, 0
            return False
        if arm in ('S', 'K'):
            return False
        if arm == 'A':
            return True
        if arm.startswith('P'):
            return tick % int(arm[1:]) == 0
        if arm == 'F2' or not self.backup:
            return self.errors >= (1 if arm == 'H1' else 2)
        return age >= 8

    def review(self, tick, positive):
        self.since, self.errors, self.backup = tick, 0, positive
