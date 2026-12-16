class SessionsController < ApplicationController
  skip_before_action :require_login
  before_action :require_no_login, only: [ :new, :create ]
  layout "sessions"

  def new
    if params[:rate_limited].present?
      flash.now[:alert] = "Too many sign-in attempts. Please wait a few minutes and try again."
    end
  end

  def create
    user = User.find_by(email: params[:email]&.strip&.downcase)

    if user&.authenticate(params[:password])
      session[:user_id] = user.id
      redirect_to after_login_path(user), notice: "Signed in successfully."
    else
      flash.now[:alert] = "Invalid email or password."
      render :new, status: :unprocessable_entity
    end
  end

  def destroy
    reset_session
    redirect_to new_session_path, notice: "Signed out successfully."
  end

  private

  def after_login_path(user)
    user.member? ? profile_path : root_path
  end
end
