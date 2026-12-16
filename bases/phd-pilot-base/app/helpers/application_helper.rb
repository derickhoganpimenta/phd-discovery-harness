module ApplicationHelper
  STATUS_BADGE_CLASSES = {
    "active" => "bg-success",
    "scheduled" => "bg-success",
    "sent" => "bg-success",
    "suspended" => "bg-warning text-dark",
    "pending" => "bg-warning text-dark",
    "cancelled" => "bg-danger",
    "inactive" => "bg-secondary",
    "failed" => "bg-danger",
    "completed" => "bg-primary",
    "admin" => "bg-dark",
    "operator" => "bg-info text-dark",
    "member" => "bg-secondary"
  }.freeze

  def status_badge(status)
    css = STATUS_BADGE_CLASSES.fetch(status.to_s, "bg-secondary")
    tag.span status.to_s.humanize, class: "badge #{css}"
  end

  def page_title(title = nil)
    content_for(:title) { title } if title
  end

  def nav_link_to(name, path)
    classes = current_page?(path) ? "nav-link active" : "nav-link"
    link_to name, path, class: classes
  end

  def flash_alert_class(type)
    type.to_sym == :notice ? "alert-success" : "alert-danger"
  end

  def membership_actions(membership)
    actions = []
    if membership.active?
      actions << { label: "Suspend Membership", path: suspend_membership_path(membership), variant: "warning" }
      actions << { label: "Cancel Membership", path: cancel_membership_path(membership), variant: "danger" }
    elsif membership.suspended?
      actions << { label: "Reactivate Membership", path: reactivate_membership_path(membership), method: :patch, confirm: "Reactivate this membership?", variant: "success" }
      actions << { label: "Cancel Membership", path: cancel_membership_path(membership), variant: "danger" }
    end
    actions
  end

  def class_session_actions(class_session)
    actions = []
    if class_session.scheduled?
      actions << { label: "Cancel Class", path: cancel_class_session_path(class_session), variant: "danger" }
      if current_user&.admin?
        actions << { label: "Mark as Completed", path: complete_class_session_path(class_session), method: :patch, confirm: "Mark this class as completed?", variant: "primary" }
      end
    end
    actions
  end
end
