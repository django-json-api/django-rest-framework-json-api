# Contributing

There are several ways to help with Django REST framework JSON:API (DJA).
You can answer a question or report a problem without setting up a development environment.

## Answer questions and share examples

Search [Discussions](https://github.com/django-json-api/django-rest-framework-json-api/discussions)
for questions about a feature you use. A short example showing the serializer,
the request and the resulting JSON can help someone spot a configuration problem.
If you write a blog post or tutorial, include the versions you used and share a
link in a relevant discussion.

## Report a bug

Search the [issue tracker](https://github.com/django-json-api/django-rest-framework-json-api/issues)
for an existing report. If you find one, add any new steps that reproduce the problem.
Otherwise, [open a bug report](https://github.com/django-json-api/django-rest-framework-json-api/issues/new?template=bug_report.md)
with the expected and actual results, a minimal code snippet or failing test,
and your Python, Django, Django REST framework and DJA versions.

If you are unsure whether something is a bug, ask in Discussions first.
Start feature proposals there too. Open a feature request when a maintainer
asks you to, and link back to the discussion.

## Improve the documentation

The documentation lives in `docs/`. For example, if a step in the getting
started guide is missing, edit `docs/getting-started.md` and try the revised
instructions in a fresh project.

After setting up the development environment below, build the documentation
from the repository root and open `docs/_build/html/index.html` in a browser.

    sphinx-build -W -b html docs docs/_build/html

Check the rendered page, including any links and code examples you changed.

## Submit a pull request

Before writing code, discuss the proposed change on a GitHub issue.
Fork the repository, clone your fork as shown below and create a branch from `main`.

* Keep the pull request focused on one change. Link the issue and explain how you tested it.
* For a bug fix, add a test that fails without the fix. Run the checks below.
* Update the documentation and add a `CHANGELOG.md` entry for user-facing changes.
* Add your name to `AUTHORS` if this is your first contribution.

## Setup development environment

### Clone

Replace `YOUR-USERNAME` with your GitHub username.

    git clone https://github.com/YOUR-USERNAME/django-rest-framework-json-api.git
    cd django-rest-framework-json-api

### Testing

Run these commands from the repository root.

     # Setup the virtual environment
     python3 -m venv env
     source env/bin/activate
     pip install -r requirements.txt

     # Format code
     black .

     # Run linting
     flake8

     # Run tests
     python -m pytest

### Running against multiple environments

You can also use the excellent [tox](https://tox.readthedocs.io/en/latest/) testing tool to run the tests against all supported versions of Python and Django.  Install `tox` globally, and then simply run:

    tox


### Setup pre-commit

pre-commit hooks is an additional option to check linting and formatting of code independent of
an editor before you commit your changes with git.

To setup pre-commit hooks first create a testing environment as explained above before running below commands:

    pip install pre-commit
    pre-commit install

## For maintainers

### Create release

To upload a release (using version 1.2.3 as the example) first setup testing environment as above before running below commands:

    python setup.py sdist bdist_wheel
    twine upload dist/*
    git tag -a v1.2.3 -m 'Release 1.2.3'
    git push --tags


### Add maintainer

In case a new maintainer joins our team we need to consider to what of following services we want to add them too:

* [Github organization](https://github.com/django-json-api)
* [Read the Docs project](https://django-rest-framework-json-api.readthedocs.io/)
* [PyPi project](https://pypi.org/project/djangorestframework-jsonapi/)
