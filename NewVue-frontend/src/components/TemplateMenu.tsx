import {
  X,
  Folder,
  FolderOpen,
  Star,
  Settings,
  Plus,
  Archive,
  Trash2,
  Upload,
  Cloud,
  Bot,
  Wand2,
  Notebook,
  Pencil,
  RefreshCcw,
} from "lucide-react";
import MenuButton from "./MenuButton";

interface TemplateMenuProps {
  isOpen: boolean;
  onClose: () => void;
}

const TemplateMenu = ({ isOpen, onClose }: TemplateMenuProps) => {
  const handleMenuItemClick = () => {
    onClose();
  };

  return (
    <>
      {isOpen && (
        <div className="fixed inset-0 backdrop-blur" onClick={onClose} />
      )}

      <div
        className={`fixed top-0 right-0 h-full w-full sm:w-96 md:w-md bg-[#2a3441] shadow-2xl z-50 transform transition-transform duration-300 ease-in-out ${
          isOpen ? "translate-x-0" : "translate-x-full"
        } flex flex-col`}
      >
        <div className="flex items-end justify-end px-4 sm:px-6 py-4">
          <button
            onClick={onClose}
            className="w-8 h-8 bg-transparent hover:bg-[#404959] rounded-lg border border-transparent hover:border-[#AFADFA] flex items-center justify-center transition-all group"
          >
            <X className="w-5 h-5 text-gray-300 group-hover:text-[#AFADFA]" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto custom-scrollbar px-4 sm:px-6 pb-4">
          <div className="space-y-1">
            <MenuButton
              icon={FolderOpen}
              label="View Templates"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Folder}
              label="My Templates"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Folder}
              label="Site Templates"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Folder}
              label="Global Templates"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Star}
              label="Favorites"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Settings}
              label="Set as Default for This Modality"
              onClick={() => handleMenuItemClick()}
            />
          </div>

          <div className="my-4 border-t border-gray-600" />

          <div className="space-y-1">
            <MenuButton
              icon={Plus}
              label="Manage Templates"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Notebook}
              label="Create New Template"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Pencil}
              label="Edit Existing Template"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Archive}
              label="Archive / Deprecate"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Trash2}
              label="Delete Template"
              onClick={() => handleMenuItemClick()}
            />
          </div>

          <div className="my-4 border-t border-gray-600" />

          <div className="space-y-1">
            <MenuButton
              icon={Upload}
              label="Import / Export"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Upload}
              label="Import from PowerScribe / CSV"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Cloud}
              label="Export Selected Templates"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={RefreshCcw}
              label="Sync with Cloud Library"
              onClick={() => handleMenuItemClick()}
            />
          </div>

          <div className="my-4 border-t border-gray-600" />

          <div className="space-y-1">
            <MenuButton
              icon={Bot}
              label="AI Tools"
              onClick={() => handleMenuItemClick()}
            />
            <MenuButton
              icon={Wand2}
              label="Auto-Generate from Example Report"
              onClick={() => handleMenuItemClick()}
            />
          </div>
        </div>
      </div>
    </>
  );
};

export default TemplateMenu;
