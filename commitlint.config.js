// Conventional Commits, enforced on every commit of a pull request (pr-checks.yml).
// The type decides the next version: fix is a patch, feat a minor, a breaking change a major.
export default {
  extends: ['@commitlint/config-conventional'],
  rules: {
    'subject-case': [2, 'always', 'lower-case'],
    'body-max-line-length': [2, 'always', 100],
  },
};
