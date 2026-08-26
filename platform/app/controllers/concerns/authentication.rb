# frozen_string_literal: true

module Authentication
  extend ActiveSupport::Concern

  included do
    helper_method :current_user, :logged_in?
  end

  def current_user
    @current_user ||= User.find_by(id: session[:user_id]) if session[:user_id]
  end

  def logged_in?
    current_user.present?
  end

  def require_login
    return if logged_in?

    redirect_to new_session_path, alert: "Please sign in."
  end

  def require_owner!(target)
    return if current_user&.admin? || target.owner_id == current_user&.id

    redirect_to dashboard_path, alert: "Access denied."
  end
end
