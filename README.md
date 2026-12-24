# Tobi's Movie Reviews

My movie reviews, built with Django. It was formerly Movies Store, a class project from CS 2340, and the
pretend store still works: you can fill a cart and check out, but nothing is really for sale.

**Live site:** https://tobitayo.pythonanywhere.com/

## What it does

- Movie reviews with half-star ratings, drafts and a private writing page
- A movie list with a cart, orders and visitor comments
- Movie requests that people can vote on

## Who can do what

| Role | Can do |
|---|---|
| Visitor | Read everything and fill a cart |
| Member | Also check out, comment on movies, and post and vote on requests |
| Writer | Also write, edit and publish reviews |
| Admin | Everything, including `/admin/` |

Anyone can sign up as a member. To make a member a writer, run `python manage.py make_writer their_username`.

## Run it yourself

You need Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp moviesstore/local_settings.example.py moviesstore/local_settings.py
```

Follow the steps inside `moviesstore/local_settings.py`, then:

```bash
python manage.py migrate
python manage.py load_reviews
python manage.py createsuperuser
python manage.py runserver
```

Open http://localhost:8000. Run the tests with `python manage.py test`.

[HOW_IT_WORKS.md](HOW_IT_WORKS.md) explains how the code fits together and why it uses Django.

Movie posters belong to their studios and are only here to identify the movies being reviewed.
