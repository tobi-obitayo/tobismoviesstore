# How this site works (and why Django)

A web app does the same few jobs over and over: read a URL, fetch some data, check who's asking,
and send back a page. Django has those jobs built in, so you mostly write the parts that are about movies.

## Run it on your computer

```bash
source .venv/bin/activate
python manage.py runserver
```

Then open http://localhost:8000. On a new computer, first run
`python3 -m venv .venv`, activate it, then run `pip install -r requirements.txt`. Copy
`moviesstore/local_settings.example.py` to `local_settings.py` and follow the steps inside it, then run
`python manage.py migrate`.

The database and `local_settings.py` stay out of git on purpose. Each computer has its own.

## Follow one click: opening a review

1. **URL.** `/reviews/3/` arrives. `moviesstore/urls.py` sends anything starting with `reviews/` to
   `reviews/urls.py`, which matches `<int:id>/` and calls `views.show` with `id=3`.
2. **View.** `show` in `reviews/views.py` looks up review 3. If it's a draft and you're not allowed to write
   reviews, it returns "not found".
3. **Model.** `TobiReview` in `reviews/models.py` describes the database table, so the view asks for a review
   in Python instead of writing SQL.
4. **Template.** `reviews/show.html` turns the review into a page. It extends `base.html`, which is why every
   page has the same navbar and footer.

Every page on the site works this way. Pick any other link and you can trace the same four steps.

## What Django does for you here

| Django feature | Where you use it | What you'd do without it |
|---|---|---|
| **Models** | `Movie`, `Order`, `TobiReview` | Write SQL by hand for every page |
| **Migrations** | `reviews/migrations/0001_initial.py` | Change the live database by hand and hope both copies match |
| **Admin** | `/admin/` | Build your own screens to manage movies and orders |
| **Accounts** | Login, signup, `@login_required` | Store passwords safely yourself, which is easy to get wrong |
| **Permissions** | `writer_required` in `reviews/views.py` | Invent your own "is this Tobi?" check |
| **Forms** | `reviews/forms.py` | Check every field and write every error message yourself |
| **Sessions** | The cart in `cart/views.py` | Find a way to remember each visitor's cart |
| **Templates** | `base.html` and `{% extends %}` | Copy the navbar into every page |
| **Security** | `{% csrf_token %}`, automatic escaping | Block forged forms and injected scripts yourself |
| **Tests** | `reviews/tests.py` | Click through the whole site after every change |

## Choices worth noticing

- **Why a new app?** Django projects are made of small apps. Reviews got their own, so the cart code didn't
  have to change at all.
- **Two kinds of review.** `movies.Review` is a short comment from any visitor. `TobiReview` is yours: longer,
  rated, and able to be a draft.
- **`OneToOneField`** means one movie has at most one Tobi review. It also lets a template go the other way,
  with `movie.tobi_review`. Compare it with `ForeignKey` on `movies.Review`, where a movie can have many.
- **`on_delete=PROTECT`** stops you deleting a movie you've reviewed. The cart uses `CASCADE`, which deletes
  the connected rows too.
- **Rules live in the model.** `TobiReview.clean()` says a published review needs a headline, rating and text.
  The writing page and the admin both follow it, and it's only written once.
- **`select_related`** fetches reviews and movies together. Without it, a page of 17 movies would make
  17 extra trips to the database.

- **Small posters.** Uploaded posters can be 10 MB each. `movies/posters.py` makes a small copy the first time
  each one is shown, and pages use that. The copies are in `media/posters/`, and are safe to delete because they
  get made again.

## When you change something

- Changed a `models.py`? Run `python manage.py makemigrations`, then `python manage.py migrate`.
- Changed anything? Run `python manage.py test`.

## How a push reaches the live site

1. You push to `main` on GitHub.
2. GitHub runs the tests (`.github/workflows/deploy.yml`). If any fail, it stops and the live site stays as it was.
3. GitHub calls `/deploy/` on the live site with a secret token.
4. `moviesstore/deploy.py` checks the token, pulls the code, checks the packages, runs `migrate` and reloads the
   site.

The token lives in two places: `DEPLOY_TOKEN` in `local_settings.py` on PythonAnywhere, and a GitHub Actions
secret with the same name. To set it up or change it:

1. Make a token: `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`
2. On PythonAnywhere, add `DEPLOY_TOKEN = 'your-token'` to `moviesstore/local_settings.py` and reload the site.
3. On your computer, run `gh secret set DEPLOY_TOKEN` and paste the same token.

It never installs packages, because that could freeze or break the running site. After changing
`requirements.txt`, run `pip install -r requirements.txt` on PythonAnywhere yourself.

If an update fails, the Actions tab on GitHub says which step, and the error log on PythonAnywhere says why.

## Try it yourself

Add a `favorite_quote` to your reviews. You'll touch the model, a migration, the form's `fields` list and the
`show.html` template, which is most of Django in one small feature.
