-- Blur Post Processing Effect
----------------------------------------
-- Assign an appearance with the following properties to the 'BlurX' variable:
-- * Vertex shader 'Ref', Fragment shader 'RefTexGaussianBlur'.
-- * Uniform setter with everything disabled except Texture activation.
-- * Render mode with everything disabled except rgba write.
-- Attach to a Camera

local function Init(self, id)
    local childIds = Candera.GetChildScriptIds(id)

    -- Check if any script components were returned.
    if childIds then
        -- Iterate over all script components found in the subtree.
        for i, childId in ipairs(childIds) do
           local component = Candera.IdToScriptComponent[childId]
           if component and component.UseThisNodesRenderingEnabledFlagToControlBlurringEnabled then
                -- Found the node that we use to control enabling/disabling this Blur effect                
                component.BlurScriptId[#(component.BlurScriptId) + 1] = id
                do return end
            end
        end
    end
    
    Candera.LogError("Did not find any script components in " .. Candera.GetName(id) .. "'s subtree")    
end

local function OnRenderImage(self, id, sourceRenderTarget, destinationRenderTarget)
    local width = sourceRenderTarget:GetWidth() / 4
    local height = sourceRenderTarget:GetHeight() / 4
    local colorFormat, depthFormat = sourceRenderTarget:GetFormat()
    local uniformType = Candera.Shader

    local renderTarget = Candera.GetTemporaryRenderTarget(width, 
              height, colorFormat, depthFormat, sourceRenderTarget)
    local renderTarget2 = Candera.GetTemporaryRenderTarget(width, 
              height, colorFormat, depthFormat, sourceRenderTarget)
    --- Blur ------------------------------------------------------------------
    local blur = self.Blur
    if not Candera.IsNullReference(blur) then
        blur:SetUniform('u_TexSize', uniformType.FloatVec2, width, height)        
        
        Candera.Blit(sourceRenderTarget, renderTarget)
        
        blur:SetUniform('u_Spread', uniformType.Float, 0.75)
        Candera.Blit(renderTarget, renderTarget2, blur)

        blur:SetUniform('u_Spread', uniformType.Float, 1.5)
        Candera.Blit(renderTarget2, renderTarget, blur)

        blur:SetUniform('u_Spread', uniformType.Float, 2)
        Candera.Blit(renderTarget, renderTarget2, blur)
        
        Candera.Blit(renderTarget2, destinationRenderTarget)
    else
        Candera.LogError('Blur appearance was not set.')
    end
    if not Candera.IsNullReference(renderTarget) then
       Candera.ReleaseTemporaryRenderTarget(renderTarget)
    end
    if not Candera.IsNullReference(renderTarget2) then
       Candera.ReleaseTemporaryRenderTarget(renderTarget2)
    end
end

return {
    Init = Init,
    Spread = 1.0,
    OnRenderImage = OnRenderImage,
    Blur = Candera.CreateReference(Candera.ReferenceType.Appearance),
}
