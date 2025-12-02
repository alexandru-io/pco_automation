from requests_oauthlib import OAuth2Session
from flask import Blueprint, Flask, request, redirect, render_template, session, url_for
import os
import pprint

from pco_automation.planning_center_service import api_url, client_id, client_secret, domain, token_url, token_updater, PlannningCenterService

bp = Blueprint("__main__", __name__)
service = PlannningCenterService()

def create_app():
    app = Flask(__name__)
    app.secret_key = os.urandom(24)

    return app

app = create_app()


@app.route("/auth")
def auth():
    authorization_url, state = service.get_pco().authorization_url(f"{api_url}/oauth/authorize")
    print(f"authorization_url: {authorization_url}, state: {state}")
    session['oauth_state'] = state
    return redirect(authorization_url)


@app.route("/auth/complete", methods=["GET"])
def callback():
    print(f"=========== {request.url}")
    print(f"request.url: {request.url}, token_url: {token_url}")
    token = service.get_pco().fetch_token(
        token_url, 
        client_secret=client_secret,
        authorization_response=request.url
    )
    session["oauth_token"] = token
    return redirect("/")


@app.route("/auth/logout")
def logout():
    service.get_pco().post(f"{api_url}/oauth/revoke", data={"token": session["oauth_token"]})
    del session["oauth_token"]
    return redirect("/")

@app.route("/")
def index():
    if "oauth_token" in session:
        next_plans: dict = service.next_plans
        next_plan_id: str = next_plans["data"][0]["id"]
        scheduled_people: dict = service.get_scheduled_people(next_plan_id)
        # email_templates.json?kind=0
        email_templates = service.email_templates
        formatted_response_plan = pprint.PrettyPrinter(indent=2).pformat(next_plans)
        formatted_response_people = pprint.PrettyPrinter(indent=2).pformat(scheduled_people)
        formatted_email_templates = pprint.PrettyPrinter(indent=2).pformat(email_templates)
        return render_template(
            "index.html",
            logged_in=False,
            next_plan=next_plans['data'],
            people=scheduled_people["data"],
            formatted_response={
                "plan": formatted_response_plan,
                "people": formatted_response_people,
                "email_templates": formatted_email_templates,
            }
        )
    else:
        return render_template("login.html")

@app.route("/next_plans")
def next_plans():
    if "oauth_token" in session:
        print(f"app.config: {app.config}")
        next_plans: dict = service.next_plans
        next_plan: str = next_plans["data"][0]
        formatted_response_plan: str = pprint.PrettyPrinter(indent=2).pformat(next_plan)
        return render_template(
            "next_plan.html",
            logged_in=False,
            next_plan=next_plan,
            formatted_response={"plan": formatted_response_plan}
        )
    else:
        return render_template("login.html")

@app.route("/scheduled_people")
def scheduled_people():
    if "oauth_token" in session:
        next_plans: dict = service.next_plans
        next_plan_id: str = next_plans["data"][0]
        scheduled_people: dict = service.get_scheduled_people(next_plan_id)
        formatted_response_people: str = pprint.PrettyPrinter(indent=2).pformat(scheduled_people)
        return render_template(
            "index.html",
            logged_in=False,
            people=scheduled_people['data'],
            formatted_response={"people": formatted_response_people}
        )
    else:
        return render_template("login.html")

@app.route("/email_templates")
def email_templates():
    if "oauth_token" in session:
        email_templates = service.email_templates
        formatted_email_templates = pprint.PrettyPrinter(indent=2).pformat(scheduled_people)
        return render_template(
            "index.html",
            logged_in=False,
            email_templates=email_templates['data'],
            formatted_response={"email_templates": formatted_email_templates}
        )
    else:
        return render_template("login.html")
