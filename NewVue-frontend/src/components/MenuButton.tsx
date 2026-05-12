import { type LucideIcon } from "lucide-react";

interface MenuButtonProps {
  icon: LucideIcon;
  label: string;
  onClick?: () => void;
}

const MenuButton = ({ icon: Icon, label, onClick }: MenuButtonProps) => {
  return (
    <button
      onClick={onClick}
      className="w-full flex items-center gap-3 px-4 py-3 bg-transparent hover:bg-[#404959] rounded-lg border border-transparent hover:border-[#AFADFA] text-left transition-all group"
    >
      <Icon className="w-5 h-5 text-gray-300 group-hover:text-[#AFADFA] shrink-0" />
      <span className="text-sm sm:text-base text-gray-200 group-hover:text-[#AFADFA] truncate">
        {label}
      </span>
    </button>
  );
};

export default MenuButton;
