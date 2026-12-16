class DashboardController < ApplicationController
  before_action :redirect_member_from_staff_area

  def show
    @members_count = Member.count
    @active_memberships_count = Membership.active.count
    @suspended_memberships_count = Membership.suspended.count
    @scheduled_classes_count = ClassSession.scheduled.count
    @upcoming_classes = ClassSession.upcoming.limit(5)
    @recent_members = Member.order(created_at: :desc).limit(5)
  end
end
