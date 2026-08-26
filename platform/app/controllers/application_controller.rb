# frozen_string_literal: true

class ApplicationController < ActionController::Base
  include Authentication

  before_action :require_login, unless: :public_controller?

  allow_browser versions: :modern, unless: :public_controller? unless Rails.env.test?

  private

  def public_controller?
    is_a?(SessionsController) || is_a?(RegistrationsController) ||
      (self.class.module_parent == Internal && self.class.name.start_with?("Internal::"))
  end
end
