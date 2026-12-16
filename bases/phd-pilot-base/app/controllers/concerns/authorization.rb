module Authorization
  extend ActiveSupport::Concern

  private

  def require_admin
    return if current_user&.admin?

    redirect_to root_path, alert: "You are not authorized to perform this action."
  end

  def require_staff
    return if current_user&.staff?

    redirect_to root_path, alert: "You are not authorized to perform this action."
  end

  def require_member_role
    return if current_user&.member?

    redirect_to root_path, alert: "You are not authorized to perform this action."
  end

  def redirect_member_from_staff_area
    return unless current_user&.member?

    redirect_to profile_path, alert: "Please use your member area."
  end
end
